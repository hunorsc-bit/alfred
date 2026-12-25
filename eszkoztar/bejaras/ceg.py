"""A Céges központ, a Tudásközpont és a Személyes ügyek végigkattintása, képernyőképekkel.

python eszkoztar/bejaras/ceg.py [KÉPMAPPA]
Kell hozzá: pip install playwright, és egy telepített Chrome vagy Chromium. Minden adat kitalált.
"""
import re,shutil,subprocess,sys,time,threading,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from datetime import timedelta,date
from alfred.mag import Mag; from alfred.beallitas import Beallitas; from alfred.szerver import Kiszolgalo
from tesztek.segitseg import AlOllama
from playwright.sync_api import sync_playwright
CHROME=next(c for c in ('google-chrome','chromium','chromium-browser','chrome') if shutil.which(c))
d=Path(tempfile.mkdtemp()); ki=Path(sys.argv[1] if len(sys.argv)>1 else tempfile.mkdtemp(prefix='alfred-kepek-')); ki.mkdir(parents=True,exist_ok=True); [x.unlink() for x in ki.glob('*.png')]
def ov(b): time.sleep(.6); return 'A garancia a nyílászárókra öt év, a beépítésre két év. Ezt az „Ablak szerződés.docx” irat 1. oldalán olvastam.'
o=AlOllama(valasz=ov); m=Mag(d/'adat' if (d/'adat').mkdir() is None else d,Beallitas(port=8798,ollama_cim=o.cim,claude_parancs=str(d/'nincs'),nev='Anna'))
ma=date.today(); N=lambda k:(ma+timedelta(days=k)).isoformat()
def T(e,**k):
    v=m.gombbol(e,k,'gep'); assert v['jo'],v; return v['szoveg']
T('ceg.adatok',nev='Mintaház Kft.',hely='3000 Hatvan, Példa út 1.',adoszam='27654320-2-10',telefon='+36 30 111 2222',email='iroda@pelda.hu',web='pelda.hu',zaro='Az ár a kelte szerinti anyagárakkal érvényes.\nFizetés: 40% előleg, a többi készültség szerint.')
U=lambda c,**k:int(T('ceg.uj',fajta='ugyfel',cim=c,**k))
kp=U('Kovács Péter',tipus='Érdeklődő',telefon='06 30 123 4567',email='kovacs.peter@pelda.hu',hely='3200 Gyöngyös, Fő út 12.',jegyzet='86 m²-es házat szeretne, tavaszi kezdéssel.')
for c,t in (('Nagy és Társa Kft.','Ügyfél'),('Dunamenti Tetőfa Zrt.','Beszállító'),('Szabó Anna','Ügyfél'),('Hatvani Szárazépítő Kft.','Alvállalkozó'),('Tóth Gábor','Érdeklődő')): U(c,tipus=t)
T('ceg.uj',fajta='bejegyzes',szulo=kp,cim='Telefonon beszéltünk, küldi a telek alaprajzát.',nap=N(-12)); T('ceg.uj',fajta='bejegyzes',szulo=kp,cim='Megjött az alaprajz, délnyugati tájolás.',nap=N(-9))
S=lambda n,q,e,a,k=27:{'nev':n,'menny':q,'egyseg':e,'ar':a,'afa':k}
T('ceg.uj',fajta='ajanlat',ugyfel='Kovács Péter',cim='86 m²-es ház, szerkezetkész',nap=N(-9),kuldve=N(-9),allapot='Elküldve',ervenyes=N(21),bevezeto='Köszönjük a megkeresést! Az alábbi ajánlatot a küldött alaprajz alapján készítettük.',zaro='Fizetés: 40% előleg.',sorok=[S('Könnyűszerkezetes falváz, szigeteléssel',142.5,'m2',38900,5),S('Tetőszerkezet, fóliával és lécezéssel',110,'m2',24500,5),S('Szállítás és daruzás',1,'db',320000)])
T('ceg.uj',fajta='ajanlat',ugyfel='Szabó Anna',cim='Ablakcsere, 6 db',nap=N(-2),kuldve=N(-2),allapot='Elküldve',ervenyes=N(28),sorok=[S('Műanyag ablak, 120x150, beépítéssel',6,'db',112000)])
T('ceg.uj',fajta='ajanlat',ugyfel='Tóth Gábor',cim='Terasz fedése',allapot='Kérés érkezett',bevezeto='24 m2, vörösfenyő'); T('ceg.uj',fajta='ajanlat',ugyfel='Nagy és Társa Kft.',cim='Iroda válaszfalak',nap=N(-20),allapot='Elfogadva',sorok=[S('Válaszfal',60,'m2',18500)])
Z=lambda c,s,b,h_,i='Bejövő',**k:int(T('ceg.uj',fajta='szamla',cim=c,szam=s,brutto=b,netto=round(b/1.27),afa=b-round(b/1.27),penznem='HUF',irany=i,nap=N(h_-15),hatarido=N(h_),**k))
Z('Dunamenti Tetőfa Zrt.','2026/T/004512',816788,5); Z('Mátra Energia Szolgáltató Zrt.','718200456123',48216,-3); Z('Gyors Fuvar Kft.','GYF-26/3391',145745,18); Z('Nagy és Társa Kft.','MH-2026-41',1409700,-6,'Kimenő'); T('ceg.fizetve',id=Z('BarkácsPont Kft.','0412-A00123/26',11280,-8))
T('ceg.uj',fajta='szerzodes',cim='Telephely bérlete',partner='Ipari Park Kft.',hatarido=N(12)); T('ceg.uj',fajta='marketing',cim='Átadott ház Gyöngyösön',csatorna='Facebook',allapot='Ötlet',mikor=N(6)); T('ceg.uj',fajta='marketing',cim='Téli ablakakció',csatorna='Hírlevél',allapot='Közzétéve',szoveg='…')
T('magan.uj',fajta='ugy',cim='Jogosítvány',hatarido=N(40),hol='pénztárca'); T('magan.uj',fajta='ugy',cim='Autó műszaki vizsga',hatarido=N(-2),jegyzet='időpontot kérni'); T('magan.uj',fajta='ugy',cim='Kazán garanciajegye',hol='kék mappa, felső polc')
# iratok egy kitalált mappában
irat=d/'Dokumentumok'; (irat/'Szerződések').mkdir(parents=True)
from alfred.jelentes import docx
(irat/'Szerződések'/'Ablak szerződés.docx').write_bytes(docx('Vállalkozási szerződés','Nyílászárók',[('Garancia','A vállalkozó a nyílászárókra öt év, a beépítésre két év garanciát vállal.\nA hibát 30 napon belül kell jelezni.')]))
(irat/'Rétegrend jegyzet.txt').write_text('Külső fal: 15 mm gipszkarton, 160 mm üveggyapot, OSB 12 mm, homlokzati hőszigetelés 100 mm.',encoding='utf-8')
(irat/'Anyaglista.csv').write_text('Tétel;db\nCsavar 5x80;2000\nÜveggyapot 160 mm;48',encoding='utf-8'); (irat/'Titkos.docx').write_bytes(b'nem zip')
szamla=d/'szamla.html'; szamla.write_text('<meta charset=utf-8><h2>Számla</h2><p>Számlaszám: ÚJ-2026-77</p><p>Eladó: Üveg és Tükör Kft.</p><p>Adószám: 12345678-2-41</p><p>Vevő: Mintaház Kft.</p><p>Számla kelte: 2026.12.20.</p><p>Fizetési határidő: 2027.01.04.</p><p>Nettó összesen: 100 000 Ft</p><p>ÁFA 27%: 27 000 Ft</p><p>Fizetendő: 127 000 Ft</p>',encoding='utf-8')
subprocess.run([CHROME,'--headless','--no-sandbox','--disable-gpu','--no-pdf-header-footer',f'--print-to-pdf={d}/Üveges számla.pdf',str(szamla)],capture_output=True)
k=Kiszolgalo(m,8798); m.indit(); threading.Thread(target=k.serve_forever,daemon=True).start(); hibak=[]
from alfred import iratok as I; import pathlib; m.iratok.javaslat=lambda: [] if m.iratok.mappak() else [str(irat)]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which(CHROME),args=['--no-sandbox'])
    def lap(w,hh,mobil,dpr):
        cx=b.new_context(viewport={'width':w,'height':hh},device_scale_factor=dpr,has_touch=mobil,is_mobile=mobil,locale='hu-HU',accept_downloads=True); g=cx.new_page(); g.on('console',lambda x:hibak.append(x.text) if x.type=='error' else None); g.on('pageerror',lambda e:hibak.append(str(e))); g.goto('http://localhost:8798/'); g.wait_for_selector('#pin'); g.fill('#pin','271828'); g.click('.fo-gomb'); g.wait_for_selector('.modulok .all:not(:empty)'); return g
    tul=lambda g:g.evaluate("[...document.querySelectorAll('body,.oldal,.modul,.torzs,.panel,.m-ablak')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.className)")
    def kep(g,n,teljes=False):
        time.sleep(.4); t=tul(g); t and print('TÚLLÓG',n,t)
        if teljes:
            v=g.viewport_size; H=g.evaluate("(()=>{const e=document.querySelector('.modul');return e?e.scrollHeight+160:0})()"); g.set_viewport_size({'width':v['width'],'height':max(v['height'],min(int(H),6000))}); time.sleep(.3); g.screenshot(path=ki/f'{n}.png'); g.set_viewport_size(v)
        else: g.screenshot(path=ki/f'{n}.png')
    def megy(g,u): g.evaluate(f"location.hash='{u}'"); time.sleep(.7)
    v=lambda g,s,**kk: g.wait_for_selector(s,timeout=8000,**kk)
    w=lap(1280,800,False,1); t=lap(390,844,True,2)
    for g,n in ((w,'g'),(t,'t')): kep(g,f'{n}-kezdo')
    for u in ('ceg/ugyfelek','ceg/ajanlatok','ceg/szamlak','ceg/vallalkozas','magan/szemelyes','tudas/dokumentumok','tudas/kereses'):
        for g,n in ((w,'g'),(t,'t')): megy(g,u); kep(g,f"{n}-{u.split('/')[1]}",True)
    # ügyfél megnyitása, bejegyzés, keresés
    for g,n in ((w,'g2'),(t,'t2')): megy(g,'ceg/ugyfelek'); g.click('.c-nevek button:has-text("Kovács")'); v(g,'.c-nev:has-text("Kovács")'); kep(g,f'{n}-ugyfel',True)
    w.fill('[data-f=bejegyzes]','Visszahívott, a jövő héten dönt.'); w.press('[data-f=bejegyzes]','Enter'); v(w,'.c-naplo li:has-text("jövő héten dönt")')
    w.fill('[data-f=ugyfelszo]','gyongyos'); time.sleep(.3); print('szűrő:',w.locator('.c-nevek li').count(),'találat')
    # új ajánlat a névjegyről, két tétellel
    t.click('text=Új ajánlat'); v(t,'.c-szerk'); print('kinek:',t.input_value('.c-alap input >> nth=0'),'szám:',t.input_value('.c-alap input >> nth=2'))
    t.fill('.c-alap input >> nth=1','Előtető a bejárathoz'); t.fill('[data-k=nev]','Acélszerkezet'); t.fill('[data-k=menny]','2,5'); t.fill('[data-k=ar]','40 001'); t.click('text=Új tétel'); t.fill('li:nth-child(2) [data-k=nev]','Üveg'); t.fill('li:nth-child(2) [data-k=ar]','85000'); print('bruttó:',t.locator('.c-vege .fo b').inner_text()); kep(t,'t2-ajanlat',True)
    t.click('.c-szerk .fo-gomb:has-text("Mentés")'); v(t,'text=Letöltés Wordben'); print('mentve:',t.locator('.c-szerk h2 >> nth=0').inner_text()); t.click('.m-valaszto button:has-text("Elküldve")'); v(t,'.m-valaszto [aria-pressed=true]:has-text("Elküldve")'); t.click('text=Teendő: rákérdezni'); v(t,'text=Felvettem a mai teendők')
    with t.expect_download() as dl: t.click('text=Letöltés Wordben')
    dl.value.save_as(ki/'ajanlat.docx'); print('letöltve:',dl.value.suggested_filename); t.click('.c-vissza'); v(t,'text=Válaszra vár')
    megy(w,'ceg/ajanlatok'); w.click('.c-sor:has-text("Kovács")'); v(w,'.c-szerk'); kep(w,'g2-ajanlat',True)
    with w.expect_download() as dl: w.click('text=Letöltés Wordben')
    dl.value.save_as(ki/'ajanlat2.docx'); w.click('.c-szerk .sor-gomb:has-text("Törlés")'); v(w,'.m-ablak .cedula'); w.click('.m-ablak .cedula .sor-gomb:has-text("Nem kérem")'); v(w,'.m-ablak',state='detached'); print('ajánlat maradt:',w.locator('.c-szerk').count())
    # számla beolvasása, bizonytalan adószám, rögzítés, kifizetés
    megy(t,'ceg/szamlak'); t.set_input_files('#szamlafajl',str(d/'Üveges számla.pdf')); v(t,'.m-ablak .c-olvasat'); kep(t,'t2-beolvasott'); print('olvasat:',t.locator('.c-olvasat').inner_text().replace('\n',' | '),'| jelölt:',[x.strip().split('\n')[0] for x in t.locator('.nezd-meg').all_inner_texts()])
    t.click('.m-ablak .fo-gomb:has-text("Rögzítem")'); v(t,'.m-lista li:has-text("Üveg és Tükör")'); t.click('.m-lista li:has-text("Üveg és Tükör") .pipa'); time.sleep(.6); print('kifizetve:',t.locator('details li:has-text("Üveg és Tükör")').count())
    megy(w,'ceg/szamlak'); w.set_input_files('#szamlafajl',str(d/'Üveges számla.pdf')); v(w,'.m-ablak .c-olvasat'); kep(w,'g2-beolvasott'); w.click('.m-ablak .fo-gomb:has-text("Rögzítem")'); time.sleep(.6); print('kétszer:',w.locator('.m-ablak .hibas[role=alert]').inner_text()); w.keyboard.press('Escape')
    # fénykép: a felismerő csak Windowson fut, itt a kimenetét adjuk meg
    from PIL import Image,ImageDraw; im=Image.new('RGB',(900,1200),'white'); ImageDraw.Draw(im).multiline_text((60,60),'SZAMLA\nSzamlaszam: KEP-77\nElado: Festek Bt.\nFizetendo: 25 400 Ft',fill='black',font_size=40); im.save(d/'foto.jpg')
    class AlOlvaso:
        def olvas(self,ut): return {'oldalak':['Számla\nSzámlaszám: KÉP-77\nEladó: Festék Bt.\nAdószám: 12345676-2-41\nSzámla kelte: 2026.12.20.\nFizetési határidő: 2027.01.04.\nNettó összesen: 20 000 Ft\nÁFA 27%: 5 400 Ft\nFizetendő: 25 400 Ft'],'kep':True,'gond':''}
        def leall(self): pass
    regi=m.iratok._uj_olvaso; m.iratok._uj_olvaso=AlOlvaso
    for g,n in ((w,'g2'),(t,'t2')): megy(g,'magan/szemelyes'); megy(g,'ceg/szamlak'); g.set_input_files('#szamlafajl',str(d/'foto.jpg')); v(g,'.m-ablak .c-kep'); kep(g,f'{n}-foto'); print('foto:',g.locator('.c-olvasat b').inner_text()); g.keyboard.press('Escape')
    m.iratok._uj_olvaso=regi
    # iratok: mappa kijelölése, átnézés, keresés, válasz
    megy(w,'tudas/dokumentumok'); w.click('.i-mappa'); v(w,'.i-lista li:has-text("Ablak szerződés")',); time.sleep(2.5); print('állás:',w.locator('.i-allas').inner_text()); kep(w,'g2-iratok',True); megy(t,'tudas/dokumentumok'); kep(t,'t2-iratok',True)
    w.click('text=Másik mappa'); w.fill('[data-f=mappaut]','/etc'); w.press('[data-f=mappaut]','Enter'); time.sleep(.5); print('tiltott:',w.locator('.oldal > .hibas').inner_text())
    for g,n in ((w,'g2'),(t,'t2')):
        megy(g,'tudas/kereses'); g.fill('#iratkeres','garancia nyilaszarokra'); g.press('#iratkeres','Enter'); v(g,'.i-sorok li'); g.click('text=Válaszolj belőlük'); v(g,'.i-valasz .eredmeny'); kep(g,f'{n}-kereses',True)
    print('találat:',w.locator('.i-sorok li b').all_inner_texts()); print('a modell kapta:', 'öt év' in o.kapott[-1]['messages'][-1]['content'])
    megy(w,'ceg/vallalkozas'); w.click('text=Veronica írja meg'); time.sleep(.4); print('Veronica:',w.input_value('#uzenet'))
    megy(w,'kezdolap'); kep(w,'g3-kezdo'); s=lap(320,640,True,2)
    for u in ('ceg/ugyfelek','ceg/ajanlatok','ceg/szamlak','ceg/vallalkozas','magan/szemelyes','tudas/dokumentumok','tudas/kereses'): megy(s,u); kep(s,'s-'+u.split('/')[1])
    megy(s,'ceg/ajanlatok'); s.click('.c-sor >> nth=0'); v(s,'.c-szerk'); kep(s,'s-ajanlat',True)
    b.close()
print('böngészőhibák:',hibak); m.leall(); k.shutdown()
