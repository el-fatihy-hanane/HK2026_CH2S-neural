from scenarios import *
assert compose('port','api','8080').endswith(':29443')
b=batch(1)
assert post(b)==202
path='/forensics/search?q='+b['logs'][0]['log_id']
with concurrent.futures.ThreadPoolExecutor(1) as pool:
    future=pool.submit(subprocess.run,[sys.executable,'api/tests/panels.py','lab','summary','war','A','B','D','G','F','C'],check=True)
    for i in range(25):
        assert post(b)==409
        assert call(path)[0]==403
        if future.done():break
        time.sleep(.45)
    future.result()

