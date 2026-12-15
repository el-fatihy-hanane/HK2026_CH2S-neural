"""Mesurer les étapes sans profiler chaque appel du moteur pandas."""
import sys, time, json, functools
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cleaning, detection, train, predict, features
times=Counter()
def measure(module,func,label):
    original=getattr(module,func)
    @functools.wraps(original)
    def timed(*args,**kwargs):
        t=time.perf_counter()
        try:
            return original(*args,**kwargs)
        finally:
            times[label]+=time.perf_counter()-t
    setattr(module,func,timed)

def run():
    mode=sys.argv[1]
    module={"train":train,"predict":predict}[mode]
    measure(cleaning.pd,"read_parquet","lecture")
    measure(module,"clean","nettoyage_avec_lecture")
    measure(module,"features","variables_avec_agregats")
    measure(features.pd.core.groupby.SeriesGroupBy,"transform","agregats_transform")
    if mode=="train":
        measure(train,"learn","apprentissage")
        measure(train.joblib,"dump","ecriture_modele")
        train.run(Path(sys.argv[2]))
    else:
        measure(detection,"tail","anomalies_y_compris_explications")
        measure(predict,"classify","prediction_avec_anomalies")
        measure(predict,"prioritize","priorites")
        measure(predict,"explain","explications")
        measure(cleaning.pd.DataFrame,"to_csv","ecriture_csv")
        out=Path(sys.argv[3])
        predict.run(Path(sys.argv[2]),out/"predictions.csv",out/"alertes.jsonl",out/"qualite.json")
    print(json.dumps(times))

if __name__=="__main__":
    run()
