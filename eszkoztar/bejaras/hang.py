"""Beszélgetés hangban, álmikrofonnal és álfelismerővel: figyelés, felolvasás, „Stop”, közbeszólás.

python eszkoztar/bejaras/hang.py [KÉPMAPPA]
Kell hozzá: pip install playwright, és egy telepített Chrome vagy Chromium. Minden adat kitalált, valódi fiókhoz nem nyúl.
"""
import shutil,json,sys,time,threading,tempfile,wave,array,math,random,subprocess
from pathlib import Path
GYOKER = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(GYOKER))
CHROME = next((c for c in ('google-chrome', 'chromium', 'chromium-browser', 'chrome', 'msedge') if shutil.which(c)), None)
from unittest import mock
from alfred.mag import Mag; from alfred.beallitas import Beallitas; from alfred.szerver import Kiszolgalo; from alfred import hang
from tesztek.segitseg import AlOllama; from tesztek.test_hang import kesz_hang
from playwright.sync_api import sync_playwright
def beszedszeru(ut,terv):
    x=array.array('h'); r=random.Random(3)
    for mp,szol in terv:
        for i in range(int(mp*48000)):
            t=i/48000; x.append(int((9000*abs(math.sin(t*12))*math.sin(t*900+3*math.sin(t*40)) if szol else 0)+r.gauss(0,25)))
    with wave.open(ut,'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(x.tobytes())
SZOVEG=[]; LATOTT=[]
def fut(p,cwd=None,**_):
    p=[p[0],*(Path(cwd)/p[1][1:]).read_text(encoding='utf-8').splitlines()]
    with wave.open(str(Path(cwd)/p[p.index('-f')+1])) as w: LATOTT.append(round(w.getnframes()/16000,2)); 
    time.sleep(.6); (Path(cwd)/(p[p.index('-of')+1]+'.txt')).write_text(SZOVEG.pop(0),encoding='utf-8'); return subprocess.CompletedProcess(p,0,b'',b'')
mock.patch.object(hang.subprocess,'run',fut).start()
d=Path(tempfile.mkdtemp()); beszedszeru(str(d / 'szol.wav'),[(1.2,0),(1.6,1),(6,0)]); beszedszeru(str(d / 'csend.wav'),[(3,0)]); o=AlOllama(valasz="A vörösfenyő és a hőkezelt kőris is jó teraszra. A vörösfenyő olcsóbb, a kőris tartósabb.")
m=Mag(d,Beallitas(port=8797,ollama_cim=o.cim,claude_parancs='nincs',nev='Anna')); m.hang=kesz_hang(d)
k=Kiszolgalo(m,8797); m.indit(); threading.Thread(target=k.serve_forever,daemon=True).start(); hibak=[]; ki=Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix='alfred-kepek-')); ki.mkdir(parents=True, exist_ok=True)
HANG="""(()=>{const L=window.__mondott=[];let h=[];const v=[{name:'Tünde',lang:'hu-HU',localService:true},{name:'Távoli',lang:'hu-HU',localService:false}];
Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>window.__nincs?[]:v,speak(u){if(!u.text)return;L.push([u.text,u.voice?.name]);h.push(setTimeout(()=>u.onend?.(),60+u.text.length*(window.__lassu||12)))},cancel(){h.forEach(clearTimeout);h=[];L.push(['CANCEL'])}}});
window.SpeechSynthesisUtterance=function(t){this.text=t}})()"""
def futtat(wav,f,**kk):
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which(CHROME),args=['--no-sandbox','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream',f'--use-file-for-fake-audio-capture={wav}','--autoplay-policy=no-user-gesture-required'])
        cx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,locale='hu-HU',permissions=['microphone'],**kk); g=cx.new_page(); g.add_init_script(HANG)
        g.on('console',lambda x:hibak.append(x.text) if x.type=='error' else None); g.on('pageerror',lambda e:hibak.append(str(e))); g.goto('http://localhost:8797/'); g.wait_for_selector('#pin'); g.fill('#pin','271828'); g.click('.fo-gomb'); g.wait_for_selector('.modulok .all:not(:empty)'); f(g); b.close()
mod=lambda g:g.evaluate("document.querySelector('.mikrofon').dataset.mod||'ki'")
def var(g,mi,mp=15):
    t=time.time()
    while mod(g)!=mi:
        if time.time()-t>mp: print('  !! nem lett',mi,'most',mod(g),g.locator('.hibas').inner_text()); return
        time.sleep(.03)
    print(f'  {mi} ({time.time()-t:.1f} mp)', g.locator('.all-cim').inner_text(),'|',g.locator('.all-al').inner_text())
def egy(g):
    print('1. Beszélj hozzám → parancs → Stop'); SZOVEG[:]=[' Új teendő, csavar rendelése.\n']
    g.click('.beszelj'); var(g,'figyel'); time.sleep(.4); g.screenshot(path=ki/'a-figyel.png'); var(g,'hall'); time.sleep(.5); g.screenshot(path=ki/'b-hall.png'); var(g,'ir'); g.screenshot(path=ki/'c-ir.png'); var(g,'beszel'); g.screenshot(path=ki/'d-beszel.png'); var(g,'ki')
    print('  felolvasta:',g.evaluate('__mondott'),'| felvétel mp:',LATOTT,'| teendők:',[s['szoveg'] for s in m.tar.sorok('SELECT szoveg FROM teendo WHERE torolve IS NULL')])
    print('  mikrofon elengedve; csatorna:',m.tar.sor("SELECT csatorna FROM uzenet WHERE ki='te' ORDER BY id DESC")); g.screenshot(path=ki/'e-utana.png')
    g.fill('#uzenet','stop'); g.screenshot(path=ki/'f-beir.png'); g.click('.kuldo'); g.wait_for_function("()=>[...document.querySelectorAll('.o')].at(-1)?.textContent.includes('Visszavontam')"); print('  stop után teendők:',[s['szoveg'] for s in m.tar.sorok('SELECT szoveg FROM teendo WHERE torolve IS NULL')])
def ketto(g):
    print('2. csend: magától abbahagyja'); g.evaluate("location.hash='alfred/beszelgetes'"); g.wait_for_selector('.mikrofon:visible'); g.click('.mikrofon'); var(g,'figyel'); var(g,'ki',12)
def harom(g):
    print('3. folyamatos beszélgetés és közbeszólás'); g.evaluate("location.hash='beallitasok'"); g.wait_for_selector('text=Folyamatos beszélgetés'); g.screenshot(path=ki/'g-beall.png',full_page=True); g.click('text=Folyamatos beszélgetés'); g.evaluate("__lassu=90")
    SZOVEG[:]=['Milyen fa jó teraszra?','Mi van ma?','Stop.','Stop.','Stop.']; g.evaluate("location.hash='alfred/beszelgetes'"); g.click('.mikrofon'); var(g,'figyel'); var(g,'hall'); var(g,'ir'); var(g,'beszel'); var(g,'hall',12); var(g,'ir'); time.sleep(1.5); print('  ',g.evaluate('__mondott').__repr__()[:600]); g.click('.mikrofon'); time.sleep(.2); print('  leállítva:',mod(g))
def negy(g):
    print('4. nincs magyar hang, nincs telepítve'); g.evaluate("__nincs=true;location.hash='alfred/beszelgetes'"); SZOVEG[:]=['Hány óra van?']; g.click('.mikrofon'); var(g,'ir'); var(g,'ki'); time.sleep(.3); print('  ',g.locator('.hibas').inner_text()); [p.unlink() for p in m.hang.mappa.iterdir()]; g.evaluate("location.hash='beallitasok'"); time.sleep(9); g.evaluate("location.hash='alfred/beszelgetes'"); g.click('.mikrofon'); time.sleep(.6); print("  ",g.locator(".hibas").inner_text(), m.hang.kesz(), g.evaluate("location.hash")); g.screenshot(path=ki/"h-nincs.png")
import types
from alfred.szerver import Belepes; Belepes(m.tar).pin_be('271828')
futtat(str(d / 'szol.wav'),egy); futtat(str(d / 'csend.wav'),ketto); futtat(str(d / 'szol.wav'),harom); futtat(str(d / 'szol.wav'),negy)
print('böngészőhibák:',hibak)
print('képek:', ki)
