"""Sentinel-titokkereső a repóra (CI: Tesztek → „Titokkeresés”). Csak a nagy biztonságú mintákat használja
(kulcsok, tokenek, privát kulcs), az értékadás-mintát nem – az a kódban túl sok hamis riasztást adna.

Futtatás:  python -m alfred.secretscan [gyökér]      -> kilépési kód 1, ha talált valamit.
A git által követett fájlokat nézi; a találatot MASZKOLVA írja ki (a titok maga nem kerül a CI-naplóba).
"""
import os
import re
import subprocess
import sys

from .sentinel import SECRET_PATTERNS, mask

STRONG = {"privát kulcs", "OpenAI-kulcs", "Google API-kulcs", "GitHub-token", "Slack-token", "AWS-kulcs", "Telegram-bot token", "JWT"}
SKIP_DIRS = ("app/_vendor/", "app/tests/")       # a tesztekben szándékosan hamis kulcsok vannak (maszkolás-tesztek)
SKIP_EXT = (".png", ".jpg", ".jpeg", ".gif", ".ico", ".zip", ".woff", ".woff2", ".ttf", ".pdf", ".db", ".exe", ".dll", ".pyd")
DB_EXT = (".db", ".sqlite", ".sqlite3", ".enc", ".amb")


def tracked(root: str) -> list:
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True, check=True).stdout
        return [p for p in out.decode("utf-8", "replace").split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        files = []
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in (".git", "__pycache__", "_vendor")]
            files += [os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/") for f in fns]
        return files


def scan_text(text: str) -> list:
    out = []
    for name, pat in SECRET_PATTERNS:
        if name not in STRONG:
            continue
        for m in re.finditer(pat, text):
            out.append({"type": name, "line": text.count("\n", 0, m.start()) + 1, "sample": mask(m.group(0))})
    return out


def scan_repo(root: str) -> list:
    hits = []
    for rel in tracked(root):
        low = rel.lower()
        if low.startswith(SKIP_DIRS):
            continue
        if low.endswith(DB_EXT):
            hits.append({"file": rel, "type": "adatbázis/mentés a repóban", "line": 0, "sample": ""})
            continue
        if low.endswith(SKIP_EXT):
            continue
        try:
            with open(os.path.join(root, rel), "rb") as f:
                text = f.read(3_000_000).decode("utf-8", "replace")
        except OSError:
            continue
        for h in scan_text(text):
            h["file"] = rel
            hits.append(h)
    return hits


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    root = argv[0] if argv else os.getcwd()
    hits = scan_repo(root)
    for h in hits:
        print(f"TITOK? {h['file']}:{h['line']} – {h['type']} {h['sample']}")
    print(f"Titokkeresés: {len(hits)} találat.")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
