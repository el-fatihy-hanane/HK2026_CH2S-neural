"""Unify collectors before computing any behavioural counts."""
import os
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "4" if key == "OMP_NUM_THREADS" else "1"
import numpy as np
import pandas as pd

FAMILIES = ("brute_force","credential_stuffing","web_scan","sqli","ddos","exfiltration","lateral_movement")
ALIASES = dict(normal="benign", bruteforce="brute_force", cred_stuffing="credential_stuffing",
               webscan="web_scan", sql_injection="sqli", d_dos="ddos", exfil="exfiltration",
               data_exfiltration="exfiltration", lateral="lateral_movement")


def utc(values):
    text = values.astype("string[pyarrow]").str.strip()
    epoch = text.str.fullmatch(r"\d{13}").fillna(False)
    local = text.str.fullmatch(r"\d{2}/\d{2}/\d{4} .*",na=False)
    dates = pd.to_datetime(text.mask(epoch | local), format="ISO8601", errors="coerce", utc=True)
    dates = dates.astype("datetime64[ns, UTC]")
    dates.loc[epoch] = pd.to_datetime(text[epoch].astype("int64"), unit="ms", errors="coerce", utc=True).astype(dates.dtype)
    civil = pd.to_datetime(text[local], format="%d/%m/%Y %H:%M:%S", errors="coerce")
    dates.loc[local] = civil.dt.tz_localize("Europe/Paris", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").astype(dates.dtype)
    return dates.where(dates.dt.year >= 2026)


def addresses(raw):
    s = raw.astype("string[pyarrow]").str.lower().str.strip()
    s = s.str.replace(r"^::ffff:", "", regex=True).str.replace(r":\d+$","",regex=True)
    # Parse a spelling once even for a busy gateway.
    def canonical(value):
        parts = value.split(".")
        if len(parts)==4 and all(1<=len(x)<=3 and x.isascii() and x.isdigit() and int(x)<256 for x in parts):
            return ".".join(str(int(x)) for x in parts)
    return s.map({k:canonical(k) for k in s.dropna().unique()}).astype("string[pyarrow]")


def byte_count(raw):
    s = raw.astype("string[pyarrow]").str.strip().str.lower()
    kb = s.str.endswith("kb",na=False)
    digits = s.str.replace(r"\s*k?b$","",regex=True).str.replace(r"[,\s]","",regex=True)
    n = pd.to_numeric(digits, errors="coerce").astype("float64") * np.where(kb,1000,1)
    return n.where((n>=0)&(n<4294967295))


def clean(path):
    d = pd.read_parquet(path, dtype_backend="pyarrow").rename(columns={"client_ip":"src_ip","host":"dst_host","ua":"user_agent"})
    n = len(d)
    d["ts"] = utc(d.timestamp)
    if "collector" not in d:
        d["collector"] = np.select([d.timestamp.str.fullmatch(r"\d{2}/\d{2}/\d{4} .*",na=False).to_numpy(bool),
                                     d.timestamp.str.fullmatch(r"\d{13}",na=False).to_numpy(bool)],
                                    ["legacy-syslog","pg-audit"],default="ancien-vector")
    d["collector"] = d.collector.fillna("inconnu")
    d["ip"] = addresses(d.src_ip)
    d["octets"] = byte_count(d.bytes_out)
    d["type"] = d.source_type.str.strip().str.lower().replace({"pg":"db","postgres":"db","sshd":"ssh"})
    # Fuse duplicate records, preferring readable values and the more precise timestamp.
    dup = d.event_id.duplicated(keep=False)
    if dup.any():
        copies = d.loc[dup].copy()
        copies["precision"] = copies.timestamp.str.contains(r"\.|\d{13}",na=False).astype(int)
        copies = copies.sort_values(["precision","timestamp"],ascending=False)
        best = copies.groupby("event_id",sort=False)[["ts","ip","octets"]].first()
        d = d.drop_duplicates("event_id").copy()
        mask = d.event_id.isin(best.index)
        for k in best:
            d.loc[mask,k] = best.loc[d.loc[mask,"event_id"],k].array
    d = d.reset_index(drop=True)
    d["ms"] = pd.to_numeric(d.duration_ms,errors="coerce").astype(float)
    d["ms"] = d.ms * np.where(d.type.eq("db").fillna(False),1000.,1.)
    d["ms"] = d.ms.where(d.ms>=0)
    faults = pd.DataFrame({
        "horodatages_irrecuperables":d.ts.isna(), "ip_invalides":d.ip.isna(),
        "octets_invalides":d.type.eq("http") & d.octets.isna(),
        "dates_locales":d.timestamp.str.fullmatch(r"\d{2}/\d{2}/\d{4} .*",na=False),
        "ip_reformatees":d.ip.notna() & d.ip.ne(d.src_ip), "source_normalisee":d.type.ne(d.source_type),
        "dates_epoch_ms":d.timestamp.str.fullmatch(r"\d{13}",na=False),
        "octets_avec_unite":d.bytes_out.astype("string[pyarrow]").str.lower().str.endswith("b",na=False),
        "durees_db_converties":d.type.eq("db") & d.duration_ms.ge(0),
        "routes_normalisees":d.endpoint.astype("string[pyarrow]").ne(d.endpoint.astype("string[pyarrow]").str.lower().str.strip().str.rstrip("/")),
        "agents_absents":d.type.eq("http") & d.user_agent.isna(),
        "durees_negatives":d.duration_ms.lt(0), "lignes_db_negatives":d.rows_returned.lt(0),
        "hors_ordre":d.ts.diff().dt.total_seconds().lt(0)})
    faults = faults.fillna(False).astype("int32")
    totals = {k:int(v) for k,v in faults.sum().items()}
    faults["lignes"]=1
    report = dict(lignes_lues=n, evenements_uniques=len(d), doublons_supprimes=n-len(d),
                  par_collecteur=faults.groupby(d.collector).sum().to_dict("index"), **totals)
    rate = max(totals[k] for k in ("horodatages_irrecuperables","ip_invalides","octets_invalides"))/max(len(d),1)
    report["decision"] = "quarantaine" if rate>=.05 else "exploiter_avec_reserve" if rate>=.01 else "exploiter"
    report["motif"] = f"Défaut le plus fréquent parmi dates, IP et octets sur événements uniques : {rate:.2%}. Réserve dès 1 %, quarantaine dès 5 %."
    if "family" in d:
        y = d.family.str.strip().str.lower().str.replace(r"[\s-]+","_",regex=True).replace(ALIASES)
        report["familles_corrigees"]=int(y.ne(d.family).sum())
        report["campagnes_absentes"]=int((y.isin(FAMILIES)&d.campaign_id.fillna("").eq("")).sum())
        conflict = d.label.ne(y.isin(FAMILIES).astype(int)).fillna(True)
        report["contradictions"]=int(conflict.sum())
        d["target"] = y.where(y.isin((*FAMILIES,"benign")) & ~conflict,"ignore")
    d["day"] = d.ts.dt.floor("D")
    return d,report
