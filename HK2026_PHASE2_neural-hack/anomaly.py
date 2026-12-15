"""Conditional upper tails learned only on nominal training observations."""
import numpy as np

SIGNALS = ["activite_ip_5min","comptes_ip","hotes_ip","sources_compte",
           "ssh_echecs","ssh_serveurs","echecs_compte","web_introuvables",
           "web_refus","web_connexions","web_routes","longueur","caracteres_speciaux",
           "db_volume","lignes_compte_heure","octets_compte_heure","repetitions_ip_route",
           "trafic_route_5min","duree_ms","web_volume"]


def profiles(x, y, names):
    refs = []
    for source in range(3):
        mask = (x[:,0]+2*x[:,1]==source) & (y=="benign")
        normal = x[mask]
        if not len(normal):
            normal=x[y=="benign"]
        refs.append(np.quantile(normal,[.05,.5,.95,.999],axis=0).astype("float32"))
    return dict(ref=np.stack(refs), idx=[names.index(k) for k in SIGNALS])


def tail(x, bundle):
    src = (x[:,0]+2*x[:,1]).astype(int)
    idx = bundle["idx"]
    limits = bundle["ref"][:,3,:][:,idx][src]
    # A second independent excess raises the confidence of an unusual behaviour.
    scale = np.maximum(limits,1)
    excess = np.maximum(x[:,idx]-np.maximum(limits,0),0)/scale
    top = np.partition(excess,-2,axis=1)[:,-2:]
    return 1-np.exp(-(.4*top.max(axis=1)+.65*top.min(axis=1)))
