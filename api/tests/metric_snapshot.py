"""Summarize only bounded metrics on a local project."""
import sys,re,json
from pathlib import Path
from urllib.request import urlopen
root=Path(__file__).resolve().parents[2]
kit=next(root.parent.glob('*/KIT'))
port=int(sys.argv[1])
assert port in (19443,29443)
data=urlopen(f'http://127.0.0.1:{port}/metrics',timeout=6).read().decode()
values={}
for file in sorted(kit.glob('contracts/metrics-*.txt')):
    for name in file.read_text().split():
        hist='# TYPE '+name+' histogram' in data
        pat=re.compile('^'+name+('_count' if hist else '')+r'(?:\{.*?\})? (\S+)$')
        samples=[float(m[1]) for l in data.splitlines() if (m:=pat.match(l))]
        values[name]=dict(series=len(samples),low=min(samples,default=None),high=max(samples,default=None),hist_count=hist)
assert len(values)==29
print(json.dumps(values,indent=1))

