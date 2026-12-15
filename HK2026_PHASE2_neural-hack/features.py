"""Daily context with independent five-minute and hourly windows."""
from cleaning import np, pd


def values(d, key):
    return d[key].astype("string[pyarrow]").fillna("").str.lower().str.strip()


def features(d):
    d = d.reset_index(drop=True)
    x = {}
    http, ssh, db = (d.type.eq(k).fillna(False) for k in ("http","ssh","db"))
    ua = values(d,"user_agent")
    endpoint = values(d,"endpoint").str.replace(r"^/api/v\d+/","/api/",regex=True)
    endpoint = endpoint.str.rstrip("/")
    host = values(d,"dst_host").str.split(".",n=1,regex=False).str[0]
    user = values(d,"user")
    user = user.mask(user.isin(["","-","anonymous","anon","unknown"]))
    auth = values(d,"auth_result")
    status = pd.to_numeric(values(d,"status").str.slice(0,3),errors="coerce").astype(float)
    rows = pd.to_numeric(d.rows_returned,errors="coerce").astype(float).clip(lower=0)
    fail = ssh & auth.isin(["failure","failed","invalid_user","invalid user","invalid-user"])
    login = endpoint.str.contains("/login",regex=False)
    forbidden = status.isin([401,403,429])
    def code(s):
        a = pd.factorize(s,sort=False)[0].astype(np.int32)
        return pd.Series(a).where(a>=0)
    ip, account, server, route = map(code,(d.ip,user,host,endpoint))
    minute = d.ts.dt.hour*60+d.ts.dt.minute
    slot, hour = minute//5, minute//60
    def agg(field, keys, fn="sum"):
        return field.groupby(keys,sort=False).transform(fn)
    def group_counts(prefix, mask, identity, fields):
        idx = mask.fillna(False)
        if not idx.any():
            for key in fields:
                x[prefix+key] = 0
            return
        groups = identity[idx]
        for key,(v,fn) in fields.items():
            x[prefix+key] = agg(v[idx],groups,fn).reindex(d.index,fill_value=0)
    x.update(ssh=ssh, base=db, interne=d.ip.str.startswith("10.",na=False),
             code_http=status, refus_http=forbidden, connexion=login, recherche=endpoint.str.contains("search",regex=False),
             methode_post=values(d,"method").eq("post"), octets=d.octets, duree_ms=d.ms,
             longueur=d.param_len, caracteres_speciaux=d.param_special_ratio,
             echec_ssh=fail, mot_de_passe=values(d,"auth_method").isin(["password","pwd"]),
             utilisateur_invalide=auth.str.contains("invalid",regex=False),
             lignes_lues=rows, erreur_db=values(d,"db_error").isin(["yes","1","true"]),
             lecture=values(d,"db_op").eq("select"),
             automatisation=ua.str.contains(r"curl|requests|bot|scanner|wget|monitor|probe|nikto|nmap"),
             navigateur=ua.str.contains(r"mozilla|shopapp"), nuit=(hour<6))
    x["activite_ip_jour"] = agg(ip,ip,"size")
    x["activite_ip_5min"] = agg(ip,[ip,slot],"size")
    x["activite_ip_heure"] = agg(ip,[ip,hour],"size")
    x["comptes_ip"] = agg(account,ip,"nunique")
    x["hotes_ip"] = agg(server,ip,"nunique")
    x["sources_compte"] = agg(ip,account,"nunique")
    group_counts("ssh_",ssh,ip,{"echecs":(fail,"sum"),"comptes":(account,"nunique"),
                                 "serveurs":(server,"nunique"),"total":(ip,"size")})
    x["echecs_compte"]=agg(fail,account)
    x["echecs_serveur_heure"]=agg(fail,[hour,server])
    group_counts("web_",http,ip,{"routes":(route,"nunique"),"introuvables":(status.eq(404),"sum"),
                                   "refus":(forbidden,"sum"),"connexions":(login,"sum"),
                                   "agents":(code(ua),"nunique"),"volume":(d.octets,"sum")})
    x["trafic_route_5min"]=agg(http,[route,slot])
    x["sources_route_5min"]=agg(ip,[route,slot],"nunique")
    x["refus_route_5min"]=agg(forbidden,[route,slot])
    x["frequence_route"]=agg(http,route)/max(1,int(http.sum()))
    x["repetitions_ip_route"]=agg(http,[ip,route])
    x["part_404"]=x["web_introuvables"]/x["activite_ip_jour"].clip(lower=1)
    group_counts("db_",db,account,{"volume":(rows,"sum"),"maximum":(rows,"max"),
                                      "requetes":(ip,"size"),"gabarits":(code(values(d,"query_template")),"nunique")})
    x["lignes_compte_heure"]=agg(rows,[account,hour])
    x["octets_compte_heure"]=agg(d.octets,[account,hour])
    x["volume_compte_jour"]=agg(d.octets,account)
    x["lecture_sensible"]=values(d,"query_template").str.contains(r"customer|export|profile|order")
    x["ssh_succes_ip"]=agg(ssh & auth.isin(["success","ok","accepted"]),ip)
    x["ssh_password_ip"]=agg(x["mot_de_passe"],ip)
    x["ssh_hotes_compte"]=agg(server.where(ssh),account,"nunique")
    x["ssh_hotes_heure"]=agg(server.where(ssh),[ip,hour],"nunique")
    x["ssh_ecarts_methodes"]=agg(x["mot_de_passe"],ip,"mean")
    x["anonyme"]=account.isna()
    x["anonymes_route_5min"]=agg(http & account.isna(),[route,slot])
    x["erreurs_route_5min"]=agg(status.isin([503,429]),[route,slot])
    x["erreurs_route_minute"]=agg(status.isin([503,429]),[route,minute])
    x["agents_identiques_route_5min"]=agg(http,[route,slot,code(ua)])
    x["part_agent_route"]=x["agents_identiques_route_5min"]/x["trafic_route_5min"].clip(lower=1)
    x["pic_route"]=x["trafic_route_5min"]*288/agg(http,route).clip(lower=1)
    sensitive=endpoint.str.contains(r"/customers|/export|/reports")
    x["route_sensible"]=sensitive
    x["lectures_ip"]=agg(sensitive,ip)
    x["lectures_compte"]=agg(sensitive,account)
    x["lectures_compte_heure"]=agg(sensitive,[account,hour])
    x["lectures_ip_5min"]=agg(sensitive,[ip,slot])
    x["octets_sensibles_ip"]=agg(d.octets.where(sensitive,0),ip)
    x["fichiers_statiques_ip"]=agg(endpoint.str.contains("/static",regex=False),ip)
    x["recherches_ip"]=agg(x["recherche"],ip)
    x["parametres_max_ip"]=agg(d.param_special_ratio,ip,"max")
    x["tentatives_compte"]=agg(login,account)
    x["comptes_ip_5min"]=agg(account,[ip,slot],"nunique")
    x["routes_ip_5min"]=agg(route.where(http),[ip,slot],"nunique")
    x.update(correlate(d,endpoint,values(d,"query_template"),http,db,x))
    frame = pd.DataFrame(x,index=d.index).astype("float32").fillna(-1)
    return frame.replace([np.inf,-np.inf],-1)


def correlate(d,endpoint,template,http,db,x):
    """Nearest compatible HTTP request in the preceding 60 ms. Never infer an identity."""
    routes = [r"/customers|/export|/reports", r"/login", r"/products/search", r"/products"]
    queries = [r"customer|export|report", r"credentials", r"search_products", r"get_product|list_products"]
    def classify(values,rules):
        return np.select([values.str.contains(rule,na=False).to_numpy(bool) for rule in rules],range(1,5),default=0)
    categories=np.where(http.to_numpy(bool),classify(endpoint,routes),classify(template,queries))
    names=["lectures_ip","parametres_max_ip","web_connexions","anonyme","erreurs_route_5min",
           "pic_route","activite_ip_jour","activite_ip_5min","octets_compte_heure","web_routes"]
    columns={f"amont_{k}":np.full(len(d),-1,dtype=np.float32) for k in names}
    ms=d.ts.astype("int64").to_numpy()//1000000
    valid=d.ts.notna().to_numpy()
    for category in range(1,5):
        segment=valid & (categories==category)
        left=np.flatnonzero(segment & http.to_numpy(bool))
        right=np.flatnonzero(segment & db.to_numpy(bool))
        if not len(left) or not len(right):continue
        left=left[np.argsort(ms[left],kind="stable")]
        ts=ms[left]
        pos=np.searchsorted(ts,ms[right],side="left")-1
        # Equal timestamps are ambiguous. Leave them unmatched, regardless of file order.
        ok=(pos>=0)&(ms[right]-ts[pos]<=60)&((pos==0)|(ts[pos]!=ts[pos-1]))
        for key in names:
            columns["amont_"+key][right[ok]]=x[key].to_numpy(dtype=np.float32,na_value=-1)[left[pos[ok]]]
    return columns
