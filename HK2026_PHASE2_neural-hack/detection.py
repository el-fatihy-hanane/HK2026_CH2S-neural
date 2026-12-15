from cleaning import np
from sklearn.ensemble import HistGradientBoostingClassifier, ExtraTreesClassifier
from anomaly import profiles, tail

SEED = 260315


def fit(x, y, names, weight=None, quick=False):
    binary = HistGradientBoostingClassifier(max_iter=45 if quick else 95, max_leaf_nodes=23,
        learning_rate=.14, min_samples_leaf=24, l2_regularization=1.5,
        early_stopping=False, random_state=SEED)
    scale = np.where(y=="benign",1.,np.where(y=="lateral_movement",10.,2.))
    binary.fit(x, y!="benign", sample_weight=weight*scale)
    forest = ExtraTreesClassifier(n_estimators=20 if quick else 48, max_depth=20,
        min_samples_leaf=2, max_features=.45, random_state=SEED, n_jobs=4)
    forest.fit(x,y,sample_weight=weight)
    return dict(binary=binary, forest=forest, names=names, **profiles(x,y,names))


def classify(x, bundle):
    forest = bundle["forest"]
    probs = forest.predict_proba(x)
    benign = list(forest.classes_).index("benign")
    confidence = 1-probs[:,benign]
    probs[:,benign] = 0
    attack = bundle["binary"].predict_proba(x)[:,1]
    known = .67*attack+.33*confidence
    # Avoid burying rare, well-supported SSH pivots under large HTTP campaigns.
    pivot = (x[:,0]==1)&(x[:,2]==1)&(x[:,bundle["names"].index("ssh_serveurs")]>=10)
    known[pivot] = np.maximum(known[pivot],attack[pivot])
    novel = tail(x,bundle)
    score = known+(1-known)*.42*novel
    names = forest.classes_[probs.argmax(axis=1)].astype(object)
    unknown = (novel>=.96)&(probs.max(axis=1)<.36)
    names[known<.54] = "benign"
    names[unknown] = "unknown"
    def col(name):
        return x[:,bundle["names"].index(name)]
    # Corroboration of a rare pivot. The label must have been learned.
    if "lateral_movement" in forest.classes_:
        lateral=(x[:,0]==1)&(x[:,2]==1)&(col("ssh_serveurs")>=8)&(col("ssh_hotes_compte")>=8)
        lateral &= (col("ssh_ecarts_methodes")>=.35)&(col("ssh_succes_ip")>=4)&(col("ssh_comptes")<=3)
        lateral &= known>.10
        names[lateral]="lateral_movement"
        unknown[lateral]=False
        score[lateral]=1-.03*(1-score[lateral])
    # Order by operational risk, never interpret the transformed score as a probability.
    # Keep predictions and alert ordering distinct. Rare high-impact classes are easily
    # drowned out by the aggregate false positives of much larger HTTP campaigns.
    exponent = np.select([names=="lateral_movement",names=="exfiltration",
                          names=="brute_force",names=="sqli"],[3.,2.,1.15,1.15],default=1.)
    score = 1-np.power(np.clip(1-score,0,1),exponent)
    # Unfamiliar behaviour with several independent extremes warrants review.
    idx=bundle["idx"]
    limits=bundle["ref"][:,3,:][:,idx][(x[:,0]+2*x[:,1]).astype(int)]
    evidence=(x[:,idx]>np.maximum(limits,1)).sum(axis=1)
    score[unknown] += (1-score[unknown])*.65*np.minimum(evidence[unknown]/3,1.)
    return score,names,novel
