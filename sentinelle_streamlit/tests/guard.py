import hashlib, json, subprocess,sys
from pathlib import Path
from urllib.request import urlopen
root=Path.cwd().parent
sub=root/"HK2026_PHASE2_neural-hack"
res=root.parent/"sentinelle-local/results"
def digest(f):
    with f.open("rb") as s:return hashlib.file_digest(s,"sha256").hexdigest()
files=[root/p for p in subprocess.check_output(["git","ls-tree","-r","--name-only","e08bd56"],cwd=root,text=True).splitlines()]
files+=list(res.glob("*"))+[root.parent/"remise-phase2/HK2026_PHASE2_neural-hack.zip"]
def fetch(port,path):
    return urlopen(f"http://127.0.0.1:{port}/"+path,timeout=6).read()
state={str(p.relative_to(root.parent)):digest(p) for p in files if p.is_file()}
assert state[str(files[-1].relative_to(root.parent))]=="ceb69f9ae26f4a2910cc92f95f4c3455c5dcaa33783309914c71b8646cb6a27a"
j=fetch(8080,"journal")
p=fetch(8080,"preuve")
assert all(x in j for x in [b"692be3d82ec7",b"Neural_Hack_Analyst",b"escalader",b"e38e70e1be8f8f99b"])
assert b"4fd35a0b4a5b7634" in p and b"d72d17d8" in p
assert json.loads(fetch(8080,"sante"))["ok"] and json.loads(fetch(3000,"api/health"))["database"]=="ok" and json.loads(fetch(29443,"health"))["status"]=="healthy"
state.update(journal=hashlib.sha256(j).hexdigest(),preuve=hashlib.sha256(p).hexdigest(),services=[29443,3000,8080])
file=Path(".local/avant.json")
if sys.argv[-1]=="avant":
    with file.open("x") as out:json.dump(state,out,indent=2)
else:
    assert state==json.loads(file.read_text())
print(len(files),len(state),"PASS",state["journal"][:12])
