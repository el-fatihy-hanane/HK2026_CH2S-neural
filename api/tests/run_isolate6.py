from scenarios import *
assert compose('port','api','8080').endswith(':29443')
script=(ROOT/'api/tests/isolate6.py').read_text()
try:print(inside(script+'\nrun('+repr(gen.canonical_json(batch(500,'mixed')))+')'))
except subprocess.CalledProcessError as exc:
    print(exc.stderr.splitlines()[-1][:100])
    raise

