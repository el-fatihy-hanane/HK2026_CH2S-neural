"""Recette automatisée de l'application locale sur profil Chrome jetable."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from PIL import Image
import json,time,psutil

folder=Path(".local/captures")
folder.mkdir(parents=True,exist_ok=True)
external=[]
def local(route):
    url=route.request.url
    if urlparse(url).hostname=="127.0.0.1":
        route.continue_()
    else:
        external.append(urlparse(url).hostname)
        route.abort()

with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True,args=["--disable-background-networking"])
    page=browser.new_page(viewport={"width":1920,"height":1080},device_scale_factor=1)
    page.route("**/*",local)
    start=time.perf_counter()
    page.goto("http://127.0.0.1:8501/")
    page.locator("h1").first.wait_for(timeout=60000)
    labels=page.locator('[data-testid="stSidebar"] [role=radiogroup] label')
    assert labels.count()==11
    for i in range(11):
        t=start if i==0 else time.perf_counter()
        label=labels.nth(i)
        name=label.inner_text().strip()[2:].strip()
        if i:label.click()
        page.get_by_role("heading",name=name,exact=True).first.wait_for(timeout=20000)
        page.wait_for_timeout(1200)
        assert page.locator('[data-testid="stException"]').count()==0
        assert "Lecture incomplète" not in page.locator("body").inner_text()
        extent=page.locator('[data-testid="stMain"]').evaluate("(e)=>[e.scrollWidth-e.clientWidth,e.scrollHeight]")
        print(i+1,name,extent,round(time.perf_counter()-t,2),flush=True)
        page.screenshot(path=folder/f"{i+1:02}.png")
        if i==5:
            page.get_by_text("Rapport",exact=True).first.click()
            for kind in ("Markdown","JSON"):
                with page.expect_download(timeout=8000) as got:
                    page.get_by_text("Télécharger le rapport "+kind,exact=True).first.click()
                data=Path(got.value.path()).read_text(encoding="utf8")
                assert "692be3d82ec7" in data and "ESCALADER" in data
            print("Exports PASS",flush=True)
    print("Hôtes externes bloqués",set(external))
    browser.close()
    p=psutil.Process(json.loads(Path(".local/pid.json").read_text(encoding="utf-8-sig"))["id"])
    print("RSS Mio",round(p.memory_info().rss/1048576,2))
for start in [0,6]:
    sheet=Image.new("RGB",(1280,1080),"#0B1120")
    for i in range(start,min(11,start+6)):
        pic=Image.open(folder/f"{i+1:02}.png")
        sheet.paste(pic.resize((640,360)),((i-start)%2*640,(i-start)//2*360))
    sheet.save(folder/f"planche{start}.png")
