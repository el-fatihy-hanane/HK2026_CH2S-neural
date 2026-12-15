from cleaning import np, pd


def prioritize(d, score, family):
    # Groups are hypotheses for triage. No training campaign ID enters this ranking.
    fam = pd.Series(family)
    actor = d.ip.fillna("sans-ip").astype(str).copy()
    by_user = fam.eq("exfiltration")
    actor = actor.where(~by_user, d.user.fillna("sans-compte").astype(str))
    burst = fam.eq("ddos")
    actor = actor.where(~burst,d.endpoint.fillna("").astype(str)+d.ts.dt.floor("30min").astype(str))
    order = np.lexsort((d.event_id.to_numpy(str),-score))
    frame = pd.DataFrame({"fam":fam,"actor":actor}).iloc[order]
    repeat = frame.groupby(["fam","actor"],sort=False).cumcount().sort_index().to_numpy()
    utility = score/(1+.55*np.log1p(repeat))
    # Reserve a first look for distinct, credible signals in less frequent classes.
    utility[family=="benign"] *= .12
    # Prefer repeated anomalies over isolated outliers on shared infrastructure.
    same_actor=frame.groupby(["fam","actor"],sort=False).fam.transform("size").sort_index().to_numpy()
    uncertain=family=="unknown"
    utility[uncertain] *= np.where(same_actor[uncertain]>=3,.60,.32)
    rank = pd.Series(utility).iloc[order].groupby(fam).rank(method="first",ascending=False).sort_index().to_numpy()
    bonus = ((rank<=np.where(family=="unknown",14,12))&(family!="benign")&(score>.35))*.92
    priority = utility + bonus
    priority[d.ts.isna().to_numpy()] = -1
    return priority
