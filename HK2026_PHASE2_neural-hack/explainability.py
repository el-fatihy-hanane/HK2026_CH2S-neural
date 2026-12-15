from cleaning import np
from detection import classify

ACTIONS = {
    "brute_force":("verifier_connexions","Vérifier les échecs et les connexions réussies qui les suivent."),
    "credential_stuffing":("verifier_compte","Comparer les tentatives au contexte du titulaire avant toute réinitialisation."),
    "web_scan":("verifier_autorisation","Consulter le calendrier des scans autorisés."),
    "sqli":("examiner_requete","Contrôler la validation des paramètres et le résultat de la recherche."),
    "ddos":("analyser_capacite","Comparer au calendrier commercial et aux erreurs de disponibilité."),
    "exfiltration":("verifier_export","Confirmer le mandat et la destination de l’export avec le responsable."),
    "lateral_movement":("escalader_incident","Vérifier le périmètre de maintenance avant d’isoler la machine."),
    "unknown":("escalader_incident","Comparer avec une activité légitime récente et demander une seconde lecture."),
    "benign":("surveiller","Aucun confinement. Contrôler si le comportement se répète.")}
LABELS = {"web_introuvables":"pages introuvables depuis cette IP", "duree_ms":"durée en ms",
          "ssh_serveurs":"serveurs SSH distincts", "ssh_comptes":"comptes SSH distincts",
          "db_volume":"lignes renvoyées au compte", "activite_ip_jour":"événements depuis cette IP",
          "comptes_ip":"comptes distincts depuis cette IP", "web_refus":"refus web depuis cette IP",
          "sources_compte":"adresses distinctes pour ce compte", "hotes_ip":"hôtes joints depuis cette IP"}


LABELS.update({
    "web_agents":"agents web distincts depuis cette IP", "web_routes":"routes distinctes depuis cette IP",
    "routes_ip_5min":"routes distinctes depuis cette IP en 5 min", "echecs_compte":"échecs SSH du compte",
    "lectures_compte":"accès sensibles du compte", "lectures_ip":"accès sensibles depuis cette IP",
    "web_volume":"octets HTTP envoyés à cette IP", "anonyme":"compte absent ou anonyme (1 = oui)",
    "interne":"adresse interne (1 = oui)", "parametres_max_ip":"part maximale de caractères spéciaux",
    "refus_http":"réponse HTTP 401, 403 ou 429 (1 = oui)", "echec_ssh":"échec SSH (1 = oui)",
    "ssh_hotes_compte":"serveurs SSH distincts pour ce compte", "part_agent_route":"part de cet agent sur la route en 5 min",
    "web_connexions":"tentatives de connexion web depuis cette IP", "lignes_compte_heure":"lignes lues par le compte en une heure",
    "activite_ip_5min":"événements depuis cette IP en 5 min", "ssh_echecs":"échecs SSH depuis cette IP",
    "trafic_route_5min":"requêtes vers la route en 5 min", "erreurs_route_5min":"réponses 503 ou 429 en 5 min",
    "octets_compte_heure":"octets envoyés au compte en une heure", "ssh_hotes_heure":"hôtes SSH joints en une heure",
    "ssh_succes_ip":"connexions SSH réussies depuis cette IP","repetitions_ip_route":"requêtes de cette IP sur la route",
    "caracteres_speciaux":"part de caractères spéciaux","longueur":"longueur des paramètres",
    "pic_route":"trafic de la route rapporté à sa moyenne sur 5 min","lecture_sensible":"lecture sensible (1 = oui)"})

def explain(d,x,score,family,priority,bundle,selected):
    if not len(selected):
        return []
    vals=x[selected]
    src=(vals[:,0]+2*vals[:,1]).astype(int)
    refs=bundle["ref"][src]
    # Replace each feature individually by its typical value, preserving source type.
    n,k=vals.shape
    variants=np.repeat(vals,k,axis=0)
    variants[np.arange(n*k),np.tile(np.arange(k),n)]=refs[:,1].ravel()
    delta=score[selected,None]-classify(variants,bundle)[0].reshape(n,k)
    delta[:,:2]=-np.inf
    delta[vals<0]=-np.inf
    basis=np.full((n,k),"médiane",dtype=object)
    # A median can coincide with the observed value. Test the boundaries of the
    # normal interval only where fewer than three positive effects were found.
    for index,label_ref in ((0,"borne basse"),(2,"borne haute")):
        weak=np.where((delta>1e-10).sum(axis=1)<3)[0]
        if not len(weak):
            break
        changes=np.repeat(vals[weak],k,axis=0)
        changes[np.arange(len(changes)),np.tile(np.arange(k),len(weak))]=refs[weak,index].ravel()
        alt=score[selected[weak],None]-classify(changes,bundle)[0].reshape(len(weak),k)
        better=(alt>delta[weak])&np.isfinite(delta[weak])
        basis[weak]=np.where(better,label_ref,basis[weak])
        delta[weak]=np.where(better,alt,delta[weak])
    result=[]
    for j,i in enumerate(selected):
        factors=[]
        for col in np.argsort(-delta[j],kind="stable")[:3]:
            name=bundle["names"][col]
            value=round(float(vals[j,col]),6)
            low,_,high,_=refs[j,:,col]
            usual=f"{low:.4g} à {high:.4g}" if low>=0 else ("non renseigné" if high<0 else f"souvent absent, p95 {high:.4g}")
            gain=float(delta[j,col])
            key=name.removeprefix("amont_")
            label=("HTTP associé probable · " if key!=name else "")+LABELS.get(key,key.replace("_"," "))
            factors.append(dict(variable=name,valeur=value,habituel=usual,impact=gain,reference=basis[j,col],
                phrase=f"{label} = {value:g} (habituel {usual}). Écart au score de référence ({basis[j,col]}) de {gain:+.3g}."))
        action,reason=ACTIONS[family[i]]
        result.append(dict(event_id=str(d.event_id.iat[i]), timestamp=d.ts.iat[i].isoformat().replace("+00:00","Z"),
            family=family[i],score=float(score[i]),priority=float(priority[i]),facteurs=factors,
            action_proposee=action,pourquoi=factors[0]["phrase"]+" "+reason))
    return result
