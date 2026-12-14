from pathlib import Path
import secrets,sys
assert sys.argv[1] in ('main','lab')
target=Path('tmp/.env' if sys.argv[1]=='lab' else '.env')
target.parent.mkdir(exist_ok=True)
with target.open('x',encoding='utf8',newline='\n') as f:
    for line in Path('.env.example').read_text(encoding='utf8').splitlines():
        key,_,val=line.partition('=')
        print(key+'='+secrets.token_hex(24) if val.startswith('change-me') else line,file=f)


