import argparse
import sys

from . import __version__, __build__
from .terminal import build, run


def _background_log():
    """pythonw alatt nincs konzol (sys.stdout None): a kimenet a data mappa naplófájljába megy (legfeljebb ~1 MB)."""
    import os
    import sys
    from .terminal import data_dir
    d = data_dir()
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "alfred-hatter.log")
    try:
        if os.path.getsize(p) > 1_000_000:
            os.replace(p, p + ".1")
    except OSError:
        pass
    from .maintenance import RotatingLog
    sys.stdout = sys.stderr = RotatingLog(p)                 # W8: futás közben is forog


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="alfred", description="Alfréd – szöveges mag")
    ap.add_argument("--db", help="SQLite fájl (alap: ~/alfred/data/alfred.db)")
    ap.add_argument("--model", help="Ollama modell (alap: qwen3:8b)")
    ap.add_argument("--once", metavar="SZÖVEG", help="egyetlen kérés végrehajtása és kilépés")
    ap.add_argument("--igenyek", nargs="?", const="", metavar="SZŰRŐ",
                    help="fejlesztési igények listája (szűrő: ügynök neve, vagy kész / összes) és kilépés")
    ap.add_argument("--gyors", action="store_true", help="gyors indulás: nincs modellteszt")
    ap.add_argument("--check", action="store_true", help="rendszerellenőrzés és kilépés")
    ap.add_argument("--web", action="store_true", help="böngészős felület indítása (alap: http://127.0.0.1:8787)")
    ap.add_argument("--port", type=int, default=8787, help="a webes felület portja")
    ap.add_argument("--host", default="127.0.0.1", help="a webes felület címe (telefonról: a Tailscale-cím)")
    ap.add_argument("--telefon", action="store_true",
                    help="webes felület telefonról (Tailscale): rövid cím + PIN-kód; a --web is bekapcsol")
    ap.add_argument("--serve", action="store_true",
                    help="a --telefon módban loopbackon hallgat, a Tailscale Serve (HTTPS) továbbít")
    ap.add_argument("--hatter", action="store_true",
                    help="háttér mód a tálcához (W4.1): webes felület ablak nélkül, a kimenet naplófájlba, token nélkül")
    ap.add_argument("--biztonsagos", action="store_true",
                    help="biztonságos mód (W4.3): csak olvasás, Telegram és háttérmunkák nélkül – hibakereséshez")
    ap.add_argument("--diagnosztika", nargs="?", const="", metavar="FÁJL",
                    help="diagnosztikai csomag (zip) adat és titok nélkül (W4.3); alap: az Asztalra")
    ap.add_argument("--winport-teszt", action="store_true", help="a platform-réteg (DPAPI, energia, memória) önellenőrzése és kilépés")
    ap.add_argument("--jogosultsagok", nargs="?", const="-", metavar="FÁJL",
                    help="a jogosultság-mátrix (PERMISSIONS.md) kiírása; FÁJL megadásával fájlba (W1.11)")
    ap.add_argument("--helyreallitas", metavar="KÓD",
                    help="a titkosítás kulcsának visszaállítása a helyreállítási kóddal (új gép / új Windows-profil, W1.12)")
    ap.add_argument("--elokeszites", action="store_true",
                    help="telepítés előtti felmérés: hálózat, hely, Ollama, modell – magyar teendőlista (M5.2) és kilépés")
    ap.add_argument("--telepites-ellenorzes", action="store_true",
                    help="telepítés utáni önellenőrzés (platform + modellpróba + hang), jelentés a Gépházba (M5.3)")
    ap.add_argument("--version", action="version", version=f"Alfréd {__version__} ({__build__})")
    args = ap.parse_args(argv)
    from . import portable
    portable.apply()                                       # M1.1: hordozhato.flag → minden útvonal a meghajtón
    if args.hatter:
        _background_log()
    if args.elokeszites:
        from . import setupflow
        from .terminal import data_dir
        items = setupflow.todo(setupflow.probe(args.model or "qwen3:4b", data_dir()))
        print(setupflow.format_todo(items))
        return 3 if setupflow.blocked(items) else 0
    if args.winport_teszt:
        from . import winport
        print(winport.selftest_report())
        return 0
    llm = None
    if args.model:
        from .llm import OllamaLLM
        llm = OllamaLLM(model=args.model)
    try:
        alfred = build(args.db, llm)
    except Exception as e:
        print(f"✗ Az indítás nem sikerült: {e}")
        return 2
    if args.biztonsagos:
        alfred.safe_mode = True
    if args.diagnosztika is not None:
        from .diag import make_package
        try:
            p = make_package(alfred, args.diagnosztika or None)
            print(f"✓ Diagnosztikai csomag: {p}\n  (adatbázis, jegyzetek, levelek, titkok és tokenek NINCSENEK benne)")
            code = 0
        except OSError as e:
            print(f"✗ A csomag nem készült el: {e}")
            code = 2
        alfred.shutdown()
        return code
    if args.helyreallitas:
        from .cryptobox import CryptoError
        try:
            alfred.store.box.recover(args.helyreallitas)
            print("✓ A titkosítás kulcsa visszaállítva ehhez a Windows-fiókhoz.")
            code = 0
        except (CryptoError, AttributeError) as e:
            print(f"✗ A helyreállítás nem sikerült: {e}")
            code = 2
        alfred.shutdown()
        return code
    if args.jogosultsagok is not None:
        md = alfred.perms.markdown()
        if args.jogosultsagok == "-":
            print(md)
        else:
            with open(args.jogosultsagok, "w", encoding="utf-8") as f:
                f.write(md)
            print(f"✓ Jogosultság-mátrix mentve: {args.jogosultsagok}")
        alfred.shutdown()
        return 0
    if args.igenyek is not None:
        print(alfred.handle(("/fejlesztes " + args.igenyek).strip()).text)
        alfred.shutdown()
        return 0
    if args.telepites_ellenorzes:
        from . import postinstall
        from .terminal import data_dir
        rep = postinstall.run(alfred, data_dir())
        print(postinstall.format_report(rep))
        alfred.shutdown()
        return 1 if rep["fails"] else 0
    if args.check:
        from . import health
        checks = health.run_checks(alfred)
        print(health.format_report(checks))
        alfred.shutdown()
        return 1 if health.summary(checks)[0] == "fail" else 0
    if args.web or args.telefon or args.hatter:
        from .web import run as run_web
        return run_web(alfred, args.host, args.port, quick=args.gyors, phone=args.telefon, serve=args.serve,
                       background=args.hatter)
    code = run(alfred, args.once, quick=args.gyors)
    if args.once is not None:
        alfred.shutdown()
    return code


if __name__ == "__main__":
    sys.exit(main())
