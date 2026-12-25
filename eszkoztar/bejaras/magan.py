"""A Magánközpont, a feladatkártyák, a szakértők és a Fejlesztés végigkattintása, képernyőképekkel.

python eszkoztar/bejaras/magan.py [KÉPMAPPA]
Kell hozzá: pip install playwright, és egy telepített Chrome vagy Chromium. Minden adat kitalált.
"""
import shutil,sys,time,threading,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from datetime import datetime,timedelta,date
from alfred.mag import Mag; from alfred.beallitas import Beallitas; from alfred.szerver import Kiszolgalo; from alfred.naptar import Naptar
from alfred import ics, magan
from tesztek.test_fiokok import AlNaptar,JELSZO
from tesztek.segitseg import AlOllama,al_claude
from playwright.sync_api import sync_playwright
CHROME=next((c for c in ('google-chrome','chromium','chromium-browser','chrome') if shutil.which(c)),None)
d=Path(tempfile.mkdtemp()); ki=Path(sys.argv[1] if len(sys.argv)>1 else tempfile.mkdtemp(prefix='alfred-kepek-')); ki.mkdir(parents=True,exist_ok=True); [x.unlink() for x in ki.glob('*.png')]
def ov(b):
    t=b["messages"][-1]["content"]
    time.sleep(.4)
    if "CÉL:" in t and "Bontsd" in t: return "Rose | Nézze meg, mi megy tavasszal a nyílászárók piacán\nZeus | Számolja ki, hány ablakot tudunk vállalni márciusban\nVeronica | Írjon posztot és hírlevelet az akcióhoz"
    if "Írj belőle rövid összegzést" in t: return "A tavaszi akcióra márciusban tizenkét ablak fér bele.\nDöntened kell: 5 vagy 10 százalék legyen a kedvezmény.\nBizonytalan: a beszállító szállítási ideje."
    return "Kész: a kért rész elkészült, három rövid pontban."
o=AlOllama(valasz=ov); c=al_claude(d,"Március közepén indulna az akció. A poszt elkészült, a képet neked kell hozzá választani.",hiba=True)
m=Mag(d,Beallitas(port=8797,ollama_cim=o.cim,claude_parancs=c,nev="Anna")); a=AlNaptar(); m.naptar=Naptar(m.tar,m.titkok,a.cim)
ma=date.today(); N=lambda k:(ma+timedelta(days=k)).isoformat()
nap=datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)
for i,(hh,p,x,hely) in enumerate([(9,60,'Helyszíni felmérés','Győr'),(15,90,'Alaprajz egyeztetés','videóhívás'),(33,60,'Rehau bemutató','Budapest'),(80,60,'Fogorvos','')]):
    t=nap.timestamp()+hh*3600; a.fajlok[f'/n/cel/{i}.ics']=ics.keszit(str(i),x,t,t+p*60,time.time(),0,hely)
if True:
    m.naptar.bekot('en@pelda.hu',JELSZO); m.szinkron()
    regi=m.tar.ora; m.tar.ora=lambda: time.time()-9*86400
    g=lambda f,**k:int(m.gombbol('magan.uj',{'fajta':f,**k},'gep')['szoveg'])
    nr=[g('napirend',cim=x,ora=t,jegyzet=j,napok=n) for x,t,j,n in [('Ébredés, zuhany','06:15','',[]),('Reggeli','07:00','zabkása, kávé',[]),('Irodai munka','07:45','',[0,1,2,3,4]),('Ebéd','12:30','',[]),('Séta a kutyával','18:00','legalább fél óra',[]),('Lefekvés','22:30','',[])]]
    kv=g('koveto',cim='Víz',cel=8,egyseg='pohár'); mg=g('koveto',cim='D-vitamin',cel=1); sz=[g('szokas',cim=x) for x in ('Olvasás 20 perc','Nincs telefon 21:00 után')]
    r1=g('rutin',cim='Reggeli rutin'); r2=g('rutin',cim='Esti rutin'); rl=[g('rutinlepes',szulo=r1,cim=x,jegyzet=j) for x,j in (('Nyújtás','5 perc'),('Hideg víz','arcmosás'),('Napi terv átnézése',''))]; g('rutinlepes',szulo=r2,cim='Másnapi ruha kikészítése'); g('rutinlepes',szulo=r2,cim='Szerszámok töltőre',napok=[0,2,4])
    l=g('lista',cim='Bevásárlás'); g('lista',cim='Barkácsbolt'); tt=[g('listatetel',szulo=l,cim=x,mennyiseg=q) for x,q in (('Tej','2 l'),('Kenyér',''),('Alma','1 kg'),('Kávé',''))]
    for k,(mk,x) in {0:('Ebéd','Gulyásleves'),1:('Vacsora','Rakott krumpli'),2:('Ebéd','Csirkepaprikás nokedlivel'),4:('Vacsora','Pizza')}.items(): g('etel',nap=magan._eltol(magan._het(ma.isoformat())[0],k),mikor=mk,cim=x)
    ed=[g('edzes',nap=n,cim=x,ora=t,perc=p) for n,x,t,p in [(N(0),'Futás','17:30',40),(N(-1),'Erősítés','18:00',50),(N(-2),'Futás','06:30',30),(N(-7),'Futás','',30),(N(-8),'Erősítés','',45),(N(-9),'Futás','',35)]]
    g('jegyzet',cim='Teraszburkolat',szoveg='Vörösfenyő, 27 mm.\nA csavarok rozsdamentesek legyenek.\nPéter szerint 4 mm hézag kell.'); g('jegyzet',cim='Karácsonyi ajándékok',szoveg='Anyának könyv')
    for x,q,e,kk in (('Villany',18500,8,'Rezsi és előfizetés'),('Lakáshitel',142000,5,'Lakás'),('Telefon',9900,15,'Rezsi és előfizetés')): sid=g('szamla',cim=x,osszeg=q,esedekes=e,kategoria=kk)
    for x,q,kk,n in (('Tankolás',21400,'Autó',0),('Nagybevásárlás',38700,'Élelmiszer',-1),('Mozi',7800,'Szórakozás',-3),('Gyógyszer',4200,'Egészség',-4)): g('kiadas',cim=x,osszeg=q,kategoria=kk,nap=max(N(n),ma.replace(day=1).isoformat()))
    g('bevetel',cim='Fizetés',osszeg=520000,nap=ma.replace(day=5).isoformat()); g('elv',cim='Este kilenc után nincs munka.'); g('elv',cim='Ajánlat csak helyszíni felmérés után megy ki.')
    m.tar.ora=regi
    P=lambda i,n,e=1:m.gombbol('magan.pipa',{'id':i,'nap':n,'ertek':e},'gep')
    for k in range(-6,1):
        for i in nr[:5 if k else 3]: P(i,N(k))
        P(kv,N(k),8 if k%2 else 5); k%3 and P(mg,N(k)); P(sz[0],N(k)); k%2 and P(sz[1],N(k)); [P(i,N(k)) for i in rl[:3 if k%2 else 2]]
    for e in ed[1:]: P(e,'')
    P(tt[0],''); P(sid,N(0)); m.gombbol('magan.nap',{'nap':N(0),'cim':'Otthoni nap','kozerzet':4,'energia':3},'gep')
    T=lambda s,**k:m.gombbol('teendo.uj',{'szoveg':s,**k},'gep')
    T('Rehau-ajánlat elküldése',nap=N(0),ora='10:00',fontos=3); T('Csavar rendelése',nap=N(0),fontos=1); T('Üveges visszahívása',nap=N(-2),fontos=2); T('Weboldal képei',nap=N(3)); T('Garázs kitakarítása'); m.gombbol('teendo.kesz',{'szam':2},'gep')
    m.gombbol('fejlesztes.uj',{'szoveg':'a kezdőlapon látszódjon a holnapi első program'},'gep'); m.gombbol('fejlesztes.uj',{'szoveg':'legyen sötét mód a naptárhoz'},'gep')
    from alfred.fejlesztes import valaszol; valaszol(d,'2','kesz','Bekerült, a következő frissítéssel jön.')
k=Kiszolgalo(m,8797); m.indit(); threading.Thread(target=k.serve_forever,daemon=True).start(); hibak=[]
U='http://localhost:8797/'
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which(CHROME),args=['--no-sandbox'])
    def lap(w,hh,mobil,dpr,**kk):
        cx=b.new_context(viewport={'width':w,'height':hh},device_scale_factor=dpr,has_touch=mobil,is_mobile=mobil,locale='hu-HU',**kk); g=cx.new_page(); g.on('console',lambda x:hibak.append(x.text) if x.type=='error' else None); g.on('pageerror',lambda e:hibak.append(str(e))); g.goto(U); g.wait_for_selector('#pin'); g.fill('#pin','271828'); g.click('.fo-gomb'); g.wait_for_selector('.modulok .all:not(:empty)'); return g
    tul=lambda g:g.evaluate("[...document.querySelectorAll('body,.oldal,.modul,.torzs,.panel,.m-ablak')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.className)")
    def kep(g,n,teljes=False):
        time.sleep(.45); t=tul(g); t and print('TÚLLÓG',n,t)
        if teljes:
            v=g.viewport_size; H=g.evaluate("(()=>{const e=document.querySelector('.modul')||document.querySelector('.alfred-lap .oldal');return e?e.scrollHeight+160:0})()"); g.set_viewport_size({'width':v['width'],'height':max(v['height'],min(int(H),6000))}); time.sleep(.3); g.screenshot(path=ki/f'{n}.png'); g.set_viewport_size(v)
        else: g.screenshot(path=ki/f'{n}.png')
    def megy(g,u): g.evaluate(f"location.hash='{u}'"); time.sleep(.7)
    w=lap(1280,800,False,1); t=lap(390,844,True,2)
    for u in magan.LAPOK:
        for g,n in ((w,'g'),(t,'t')): megy(g,'magan/'+u); kep(g,f'{n}-{u}',True)
    v=lambda g,s,**k: g.wait_for_selector(s,timeout=6000,**k)
    # telefon: bevásárlás felvétel, fókusz, pipa, szerkesztés, törlés csúszkával, visszahozás
    megy(t,'magan/bevasarlas'); t.fill('[data-f=tetel]','Vaj'); t.fill('[data-f=db]','2 db'); t.press('[data-f=db]','Enter'); v(t,'.m-lista li:has-text("Vaj")'); print('üres mező:',repr(t.input_value('[data-f=tetel]')),'fókusz:',t.evaluate("document.activeElement.dataset.f"))
    t.click('.m-lista li:has-text("Vaj") .pipa'); v(t,'.m-lista li.megvan:has-text("Vaj")')
    t.click('.m-lista li:has-text("Kenyér") .tobb'); v(t,'.m-ablak'); kep(t,'t2-ablak'); t.fill('.m-ablak input','Kovászos kenyér'); t.click('.m-ablak .fo-gomb'); v(t,'.m-lista li:has-text("Kovászos kenyér")')
    t.click('.m-lista li:has-text("Alma") .tobb'); t.click('.m-ablak .sor-gomb:has-text("Törlés")'); v(t,'.m-ablak .cedula'); kep(t,'t2-torles')
    def huz(g,s):
        e=g.locator(s); bb=e.bounding_box(); g.mouse.move(bb['x']+30,bb['y']+28); g.mouse.down()
        for i in range(1,25): g.mouse.move(bb['x']+30+(bb['width']-50)*i/24,bb['y']+28)
        g.mouse.up()
    huz(t,'.m-ablak .csuszka input'); v(t,'.m-ablak',state='detached'); v(t,'.m-kuka'); print('alma:',t.locator('.m-lista li:has-text("Alma")').count()); t.click('.m-kuka summary'); t.click('.m-kuka .sor-gomb'); v(t,'.m-lista li:has-text("Alma")'); print('visszahozva')
    # teendő
    megy(t,'magan/teendok'); t.fill('[data-f=teendo]','Lépcsőkorlát ára'); t.locator('.m-napok label:has-text("Fontos") input').check(); t.click('.m-uj .fo-gomb'); v(t,'.m-lista li:has-text("Lépcsőkorlát") .f3'); t.click('text=Mind mára'); time.sleep(.6); print('elmaradt:',t.locator('h2:has-text("Elmaradt")').count())
    t.click('.m-lista li:has-text("Lépcsőkorlát") .tobb'); v(t,'.m-ablak'); kep(t,'t2-teendo'); t.keyboard.press('Escape')
    # napirend, követő, közérzet
    megy(t,'magan/ma'); t.click('.plusz[aria-label="Új napirendi pont"]'); t.locator('.m-ablak input').nth(0).fill('Könyvelés'); t.locator('.m-ablak input[type=time]').fill('16:00'); t.click('.m-ablak .fo-gomb'); v(t,'.m-szal li:has-text("Könyvelés")'); t.click('[aria-label="Egy hozzá: Víz"]'); v(t,'text=6 / 8 pohár'); t.click('.m-skala button:has-text("Remek")'); time.sleep(.5); print('közérzet:',t.locator('.m-skala [aria-pressed=true]').first.inner_text())
    t.fill('.m-napnev','Műhelynap'); t.press('.m-napnev','Tab'); time.sleep(.5); t.click('.m-het button >> nth=2'); time.sleep(.6); print('nap:',t.locator('.m-hos h2').inner_text()); kep(t,'t2-tegnap'); t.click('text=Vissza a mához'); time.sleep(.5); print('nap neve:',t.input_value('.m-napnev'))
    # pénz
    megy(t,'magan/penz'); t.fill('[data-f=osszeg]','12 500'); t.fill('[data-f=mire]','Festék'); t.locator('.kat label:has-text("Lakás") input').check(); t.click('.m-uj .fo-gomb'); v(t,'.m-lista li:has-text("Festék")'); t.fill('[data-f=osszeg]','abc'); t.click('.m-uj .fo-gomb'); time.sleep(.5); print('hiba:',t.locator('.oldal > .hibas').inner_text())
    t.click('.elozo'); time.sleep(.6); print('előző hónap:',t.locator('.m-lapozo h2').inner_text(), t.locator('.fo b').inner_text()); megy(t,'magan/naptar'); t.click('text=Ez a hónap'); time.sleep(.5)
    # naptár: emlékeztető és törlése
    t.fill('[data-f=emlek]','holnap 9-kor: üveges visszahívása'); t.click('.uj .fo-gomb'); v(t,'.idorend li:has-text("üveges visszahívása")',) if t.locator('.idorend li:has-text("üveges visszahívása")').count() else v(t,'.idorend li:has-text("Üveges visszahívása")'); t.wait_for_function("()=>document.querySelector('.oldal [role=status]')?.textContent"); print('emlékeztető:',t.locator('.oldal [role=status]').inner_text().split('\n')[0]); t.locator('.idorend .sor-gomb').last.click(); v(t,'.m-ablak .cedula'); huz(t,'.m-ablak .csuszka input'); v(t,'.m-ablak',state='detached'); print('emlékeztető törölve')
    # jegyzet: írás, rajz, mentés újratöltés után
    megy(w,'magan/jegyzet'); w.click('.plusz[aria-label="Új jegyzet"]'); time.sleep(.5); w.fill('.m-jegycim','Előtető'); w.fill('.m-lapja textarea','3 méter széles, üvegezett.\nGerenda: 12×20.'); w.click('text=Rajz'); bb=w.locator('.m-rajz').bounding_box()
    def vonal(pts):
        w.mouse.move(bb['x']+pts[0][0],bb['y']+pts[0][1]); w.mouse.down(); [w.mouse.move(bb['x']+x,bb['y']+y,steps=8) for x,y in pts[1:]]; w.mouse.up()
    vonal([(60,260),(60,160),(260,110),(260,260)]); w.click('.toll-1'); vonal([(60,160),(300,100)]); w.click('.toll-3'); vonal([(10,42),(140,42)]); time.sleep(1.6); print('mentés:',w.locator('.m-eszkozsor [role=status]').inner_text()); kep(w,'g2-rajz'); w.reload(); v(w,'.m-jegycim'); time.sleep(.6); print('újratöltés után:',w.input_value('.m-jegycim'), m.tar.sor("SELECT adat FROM magan WHERE fajta='jegyzet' ORDER BY id DESC")['adat'][:200]); kep(w,'g2-rajz2')
    w.click('text=Rajz'); w.click('.toll-radir'); bb=w.locator('.m-rajz').bounding_box(); vonal([(180,118),(182,140)]); time.sleep(1.4); print('radír után vonal:',len(json.loads(m.tar.sor("SELECT adat FROM magan WHERE fajta='jegyzet' ORDER BY id DESC")['adat'])['rajz']))
    # feladatkártyák
    megy(w,'alfred/feladatok'); w.fill('#cel','Tavaszi akció a nyílászárókra, poszttal és ütemtervvel'); w.click('text=Készíts tervet'); v(w,'.munka.terv'); time.sleep(.5); kep(w,'g2-terv'); w.click('.lepesek li:has-text("Rose") .sor-gomb'); time.sleep(.6); print('lépések:',w.locator('.lepesek li').count()); w.click('text=Indulhat'); time.sleep(.3); megy(t,'alfred/feladatok'); kep(t,'t2-fut'); v(w,'.munka.kesz'); w.locator('.lepesek summary').first.click(); time.sleep(5.5); print('nyitva maradt:',w.locator('.lepesek details[open]').count()); kep(w,'g2-kesz'); megy(t,'alfred/feladatok'); kep(t,'t2-kesz')
    r=w.request.get(U+'api/munka/1/jelentes'); print('jelentés:',r.status,r.headers.get('content-disposition'),len(r.body()))
    w.fill('#cel','Törlendő próba'); w.click('text=Készíts tervet'); v(w,'.munka.terv'); w.click('.munka.terv .sor-gomb:has-text("Törlés")'); v(w,'.munka .cedula'); kep(w,'g2-munkatorles'); w.click('.cedula .sor-gomb:has-text("Nem kérem")'); v(w,'.munka .cedula',state='detached')
    for u,n in (('auto/ugynokok','ugynokok'),('auto/fejlesztes','fejlesztes'),('rendszer/frissites','frissites'),('alfred/ai','ai'),('beallitasok','beallitasok')):
        for g,x in ((w,'g'),(t,'t')): megy(g,u); kep(g,f'{x}3-{n}',True)
    megy(t,'auto/fejlesztes'); t.fill('#fejl','nagyobb betűk a listán'); t.click('text=Felveszem'); v(t,'.fejl-lista li:has-text("Nagyobb betűk")'); print('közös fájl:',(d/'fejlesztes'/'keresek.json').read_text()[:300])
    # beszélgetés szakértővel
    megy(t,'alfred/beszelgetes'); t.fill('#uzenet','Hogyan osszam be a holnapi napomat?'); t.press('#uzenet','Enter'); v(t,'.o footer:has-text("Friday")'); kep(t,'t3-friday'); print(t.locator('.o footer').last.inner_text())
    kk=lap(320,568,True,2)
    for u in ('magan/ma','magan/teendok','magan/naptar','magan/bevasarlas','magan/edzes','magan/penz','magan/jegyzet','alfred/feladatok'): megy(kk,u); kep(kk,'k-'+u.replace('/','-'),True)
    b.close()
print('böngészőhibák:',hibak[:8],'képek:',ki); k.shutdown(); m.leall(); o.bezar(); a.bezar()
