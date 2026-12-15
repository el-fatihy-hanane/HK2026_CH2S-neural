"""Adaptateur optionnel pour le laboratoire local Neural_Hack, hors exécution du jury."""
import argparse
import base64
import json
import os
from pathlib import Path
import sys
import uuid

def require(ok,message):
    if not ok:
        raise RuntimeError(message)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--phase1",type=Path,required=True)
    cli.add_argument("--input",type=Path,required=True)
    cli.add_argument("--results",type=Path,required=True)
    opt=cli.parse_args()
    root=opt.phase1.resolve()
    sys.path[:0]=[str(root/"api/tests"),str(root/"api")]
    os.environ.update(COMPOSE_ENV_FILES="tmp/.env",HK_PUBLIC_PORT="29443",HK_GRAFANA_PORT="29300",
        COMPOSE_PROJECT_NAME="hk2026-neural-final",COMPOSE_FILE=os.pathsep.join(("docker-compose.yml","api/tests/profile.yml")))
    import scenarios as lab
    from app import hklib as hk
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes
    import pyarrow.parquet as pq
    require(lab.ROOT==root and lab.compose("port","api","8080").endswith(":29443"),"Laboratoire requis")
    alerts=[json.loads(r) for r in (opt.results/"alertes.jsonl").read_text(encoding="utf8").splitlines()]
    selected=[a for a in alerts if a["family"] in ("brute_force","sqli","ddos")][:2]
    require(len(selected)==2,"Deux alertes compatibles sont nécessaires")
    ids=[a["event_id"] for a in selected]
    events=pq.read_table(opt.input,filters=[("event_id","in",ids)],columns=["event_id","source_type","status","auth_result"]).to_pylist()
    g=lab.gen
    key=g.derive_dev_private_key()
    b=lab.batch(2,key=key)
    logs=[]
    for a in selected:
        e=next(r for r in events if r["event_id"]==a["event_id"])
        src=e["source_type"].strip().lower().replace("sshd","ssh")
        status=str(e["status"])[:3]
        logs.append(dict(log_id=str(uuid.uuid5(uuid.UUID(b["batch_id"]),a["event_id"])),
            timestamp=a["timestamp"],source_type=src,source_node="sentinelle-demo",
            src_ip="192.0.2.1",dst_ip="192.0.2.2",subject_id="demo-"+a["event_id"],actor="anonyme",
            action="revue "+a["action_proposee"],status=int(status) if status.isdigit() else 0,
            free_text="Simulation "+a["event_id"]+" "+str(e["auth_result"] or ""),
            event_type=a["family"]))
    b["logs"]=logs
    payload=g.canonical_json(logs)
    b["signature"]=base64.b64encode(key.sign(payload,ec.ECDSA(hashes.SHA256()))).decode()
    b["payload_hash"]=g.sha256_hex(payload)
    b["pow_nonce"],_=g.find_pow(b["pow_challenge"],b["payload_hash"],b["pow_difficulty"])
    require(not g.verify_batch(b),"Contrat du générateur")
    code=lab.post(b)
    require(code==202,f"Ingestion HTTP {code}")
    lab.wait_for(lambda:lab.check_db(b,"normal")=="ok",90)
    case="soc-"+b["batch_id"]
    headers={"X-HK-Role":"investigator","X-HK-Case-ID":case,"X-HK-Reason":"Revue controlee Sentinel demo"}
    log=logs[0]["log_id"]
    code,p=lab.call("/forensics/search?q="+log,h=headers)
    require(code==200 and "actor" not in p["log"] and p["log"]["log_id"]==log,"Recherche masquée")
    proof=p["merkle_proof"]
    leaves=hk.merkle_leaves(logs)
    require(proof["valid"] and proof["leaf_hash"]==leaves[0].hex() and proof["root"]==hk.merkle_root(leaves)
        and hk.verify_merkle_proof(leaves[0].hex(),proof["siblings"],proof["root"]),"Merkle")
    require(lab.inside("""import asyncio,psycopg
from app.main import Settings
from app.ledger import verify_chain
async def run():
    async with await psycopg.AsyncConnection.connect(Settings().db_dsn) as c:
        print(await verify_chain(c,'custody'))
asyncio.run(run())""")=="True","Garde")
    code,audit=lab.call("/audit/access?case_id="+case,h=headers)
    require(code==200 and audit["chain_valid"],"Chaîne d'audit")
    row=next(r for r in audit["entries"] if r["action"]=="forensic_search" and r["result"]=="allowed")
    recap=dict(event_id=ids[0],log_id=log,lot=b["batch_id"],date_source=selected[0]["timestamp"],
        ingestion=b["created_at"],signature="P-256 vérifiée",difficulte=b["pow_difficulty"],
        copies_identiques=3,lecture="masquée",racine=proof["root"],merkle="PASS",garde="PASS",
        audit=f"{row['at']} · {row['action']} · {row['result']} · chaîne valide",autre_event=ids[1],autre_log=logs[1]["log_id"])
    (opt.results/"preuve_phase1.json").write_text(json.dumps(recap,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps(recap))


if __name__=="__main__":
    main()
