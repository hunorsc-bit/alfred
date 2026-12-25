"""A teljes felület végigkattintása telefon- és Legion Go-méretben, képernyőképekkel.

python eszkoztar/bejaras/felulet.py [KÉPMAPPA]
Kell hozzá: pip install playwright, és egy telepített Chrome vagy Chromium. Minden adat kitalált, valódi fiókhoz nem nyúl.
"""
import shutil,sys,time,threading,json,tempfile
from pathlib import Path
GYOKER = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(GYOKER))
CHROME = next((c for c in ('google-chrome', 'chromium', 'chromium-browser', 'chrome', 'msedge') if shutil.which(c)), None)
from datetime import datetime,timedelta
from alfred.mag import Mag; from alfred.beallitas import Beallitas; from alfred.szerver import Kiszolgalo; from alfred.naptar import Naptar
from alfred import ics
from tesztek.test_fiokok import AlNaptar,AlImap,level,JELSZO
from tesztek.segitseg import AlOllama,al_claude
from playwright.sync_api import sync_playwright
d=Path(tempfile.mkdtemp()); ki=Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix='alfred-kepek-')); ki.mkdir(parents=True, exist_ok=True); [x.unlink() for x in ki.glob('*.png')]
V="Kedves Péter!\n\nKöszönjük a megkeresést. A nyolc ablakra holnap délig küldök ajánlatot.\n\nÜdvözlettel:\nAnna"
o=AlOllama(valasz=V); c=al_claude(d,"A kérdést nem az ár dönti el, hanem az, hogy mennyire szigetel az ablak a téli hónapokban.")
m=Mag(d,Beallitas(port=8796,ollama_cim=o.cim,claude_parancs=c,nev="Anna"))
a=AlNaptar(); m.naptar=Naptar(m.tar,m.titkok,a.cim)
nap=datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)
for i,(h,p,x,hely) in enumerate([(9,60,'Helyszíni felmérés','Győr'),(11.5,30,'Beszállítói hívás',''),(15,90,'Alaprajz egyeztetés','videóhívás'),(33,60,'Rehau bemutató','Budapest')]):
    t=nap.timestamp()+h*3600; a.fajlok[f'/n/cel/{i}.ics']=ics.keszit(str(i),x,t,t+p*60,time.time(),0,hely)
AlImap.levelek={"7":level("Kovács Péter <peter@pelda.hu>","Ajánlatkérés nyolc ablakra","Jó napot!\n\nEgy készülő családi házhoz keresünk nyolc háromrétegű ablakot, beépítéssel. Meg tudnák mondani, mennyibe kerülne, és mikorra lenne meg?\n\nKöszönettel:\nKovács Péter"),"8":level("Rehau képviselet <info@rehau.pelda>","Szállítási határidő módosult","A szállítás két nappal később indul."),"9":level("Akciók <hirlevel@bolt.hu>","Hatalmas akció","x",List_Unsubscribe="<x>")}
m.posta.imap=AlImap
k=Kiszolgalo(m,8796); m.indit(); threading.Thread(target=k.serve_forever,daemon=True).start(); hibak=[]
U='http://localhost:8796/'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which(CHROME),args=['--no-sandbox'])
    def lap(w,h,mobil,dpr,**kk):
        cx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=dpr,has_touch=mobil,is_mobile=mobil,locale='hu-HU',timezone_id='Europe/Budapest',**kk); g=cx.new_page(); g.on('console',lambda x:hibak.append(x.text) if x.type=='error' else None); g.on('pageerror',lambda e:hibak.append(str(e))); g.goto(U); g.wait_for_selector('#pin'); return g
    def be(g): g.fill('#pin','271828'); g.click('.fo-gomb'); g.wait_for_selector('.modulok .all:not(:empty)')
    tul=lambda g:g.evaluate("[...document.querySelectorAll('body,.oldal,.modul,.kezdolap,.folyam,.torzs')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.className)")
    def kep(g,n): time.sleep(.5); g.screenshot(path=ki/f'{n}.png'); t=tul(g); t and print('TÚLLÓG',n,t)
    def megy(g,u): g.evaluate(f"location.hash='{u}'"); time.sleep(.6)
    g=lap(390,844,True,2); kep(g,'t00-belepes'); be(g); kep(g,'t01-kezdo-ures')
    megy(g,'admin/fiokok'); f=g.locator('details.fiok').nth(0); f.locator('summary').click(); f.locator('input').nth(0).fill('en@gmail.com'); f.locator('input').nth(1).fill('rosszjelszo12345'); f.locator('.fo-gomb').click(); g.wait_for_function("()=>document.querySelector('details.fiok .hibas').textContent"); print('rossz jelszó:',f.locator('.hibas').inner_text())
    f.locator('input').nth(1).fill('jojelszo12345678'); f.locator('.fo-gomb').click(); g.wait_for_selector('div.fiok')
    f=g.locator('details.fiok').nth(0); f.locator('summary').click(); f.locator('input').nth(0).fill('en@pelda.hu'); f.locator('input').nth(1).fill(JELSZO); f.locator('.fo-gomb').click(); g.wait_for_function("()=>document.querySelectorAll('div.fiok').length===2"); print('mindkét fiók bekötve')
    g.locator('summary:has-text("Új kulcs")').click(); p=g.locator('.panel',has_text='API-kulcsok'); p.locator('input').nth(0).fill('Tárhely'); p.locator('input').nth(1).fill('valami-hosszu-kulcs-4821'); p.locator('.fo-gomb').click(); g.wait_for_selector('text=…4821'); print('titok az oldalon:','valami-hosszu' in g.content()); kep(g,'t02-fiokok')
    megy(g,'magan/teendok')
    for t in ('Rehau-ajánlat elküldése','Üveges visszahívása','Csavar rendelése'): g.fill('[data-f=teendo]',t); g.click('.m-uj .fo-gomb'); g.wait_for_selector(f'.m-lista li:has-text("{t}")')
    g.locator('.m-lista .pipa').first.click(); g.wait_for_selector('.m-lista .megvan'); kep(g,'t03-teendok')
    megy(g,'magan/naptar'); g.fill('[data-f=emlek]','holnap 9-kor: üveges visszahívása'); g.click('.uj .fo-gomb'); g.wait_for_function("()=>document.querySelector('.oldal [role=status]')?.textContent"); print('emlékeztető:',g.locator('.oldal [role=status]').inner_text().replace('\n',' | ')); kep(g,'t04-naptar')
    megy(g,'ceg/levelek'); g.wait_for_selector('.levelsorok li'); kep(g,'t05-levelek'); g.locator('.levelsorok button').first.click(); g.wait_for_selector('.levelszoveg'); g.fill('#keres','holnap délig küldök ajánlatot'); g.click('text=Fogalmazd meg'); g.wait_for_function("()=>document.querySelector('#valasz').value.length>20"); kep(g,'t06-level')
    g.click('text=Tovább a jóváhagyáshoz'); g.wait_for_selector('.folyam .cedula'); time.sleep(1.2); kep(g,'t07-jovahagyas'); print('téma:',g.evaluate("document.documentElement.dataset.tema"),'|',g.locator('.all-cim').inner_text())
    megy(g,'kezdolap'); kep(g,'t08-kezdo'); megy(g,'ertesitesek'); kep(g,'t09-ertesitesek'); megy(g,'alfred/beszelgetes'); g.wait_for_selector('.folyam .cedula')
    g.locator('.cedula .sor-gomb',has_text='Teljes szöveg').click(); time.sleep(.3); kep(g,'t07b-teljes'); print('teljes szöveg látszik:', g.evaluate("(()=>{const p=document.querySelector('.cedula p');return p.scrollHeight<=p.clientHeight+2})()")); g.locator('.cedula .sor-gomb',has_text='Nem kérem').click(); g.wait_for_selector('.folyam .cedula',state='detached')
    def ir(t): g.fill('#uzenet',t); g.press('#uzenet','Enter'); g.wait_for_function("()=>document.querySelector('#uzenet').value===''"); g.wait_for_function("()=>!document.querySelector('.dolgozom')",timeout=9000); time.sleep(.3)
    ir('mi van ma?'); kep(g,'t10-beszel'); ir('köszönöm'); time.sleep(3.2); kep(g,'t11-koszon')
    for u in ('ceg/ugyfelek','tavoli/pc','admin/jogok','admin/biztonsag','admin/felhasznalok','auto/folyamatok','auto/szabalyok','rendszer/teljesitmeny','rendszer/naplok','rendszer/hibak','alfred/feladatok','alfred/dontesek','alfred/ai','beallitasok','tudas/kereses','terv/haromd'): megy(g,u); kep(g,'t2-'+u.replace('/','-'))
    g.go_back(); time.sleep(.3); print('visszalépés:',g.evaluate('location.hash'))
    w=lap(1280,800,False,1.5); be(w); kep(w,'g01-kezdo')
    for u in ('ceg/levelek','magan/naptar','rendszer/teljesitmeny','projekt/projektek','admin/fiokok','alfred/beszelgetes','alfred/feladatok','ertesitesek','beallitasok'): megy(w,u); kep(w,'g-'+u.replace('/','-'))
    kk=lap(320,568,True,2); be(kk); kep(kk,'k01-kezdo'); megy(kk,'alfred/beszelgetes'); kep(kk,'k02-beszel')
    r=lap(390,844,True,2,reduced_motion='reduce'); be(r); megy(r,'alfred/beszelgetes'); kep(r,'r01')
    megy(w,'alfred/beszelgetes'); time.sleep(4); print('nyugalmi képkockák 2 mp alatt:',w.evaluate("()=>new Promise(r=>{let n=0;const e=CanvasRenderingContext2D.prototype.clearRect;CanvasRenderingContext2D.prototype.clearRect=function(...a){if(this.canvas.isConnected)n++;return e.apply(this,a)};setTimeout(()=>r(n),2000)})"))
    b.close()
print('böngészőhibák:',[h for h in hibak if '502' not in h and '400' not in h][:8]); k.shutdown(); m.leall(); o.bezar(); a.bezar()
print('képek:', ki)
