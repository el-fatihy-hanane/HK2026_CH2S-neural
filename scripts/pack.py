from pathlib import Path
import runpy,shutil,sys,subprocess,zipfile,hashlib,re
team=Path.cwd()
assert re.fullmatch('[A-Za-z0-9-]+',sys.argv[1])
tool=team.parent/'Phase 1 HK_2026/KIT/scripts/remettre.py'
keep=runpy.run_path(str(tool))['keep']
dest=team.parent/sys.argv[1]
dest.mkdir()
target=dest/team.name
target.mkdir()
for p in team.rglob('*'):
 if p.is_file() and not p.is_symlink() and keep(p,team) and not p.match('preuves/profile-run*.json'):
    q=target/p.relative_to(team)
    q.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(p,q)
subprocess.run([sys.executable,str(tool),str(target)],check=True)
z=dest/(team.name+'.zip')
assert hashlib.sha256(z.read_bytes()).hexdigest()==z.with_suffix('.sha256').read_text().split()[0]
secrets=[v.encode() for env in (team/'.env',team/'tmp/.env') if env.exists() for line in env.read_text().splitlines() for k,_,v in [line.partition('=')] if len(v)>15 and any(t in k for t in ['PASSWORD','APPROVAL','TOKEN','MASTER_KEY','HMAC_KEY'])]
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None
 for name in f.namelist():
    assert Path(name).name!='.env' and not name.endswith(('.env','.pem','.key','.pfx','.p12','.zip','.bak','.dump','.token','.secret'))
    data=f.read(name)
    assert not re.search(b'-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----',data),name
    assert not any(s in data for s in secrets),name
 f.extractall(dest/'extrait')
print('CRC SHA secrets PASS')
