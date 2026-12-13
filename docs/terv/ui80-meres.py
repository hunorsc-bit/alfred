"""UI-80 F0: hány különböző hex szín és font-family van a felület forrásában.
Futtatás a repó gyökeréből: python docs/terv/ui80-meres.py"""
import glob, os, re, collections

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "app", "alfred")
files = sorted(set(glob.glob(os.path.join(ROOT, "uiw*.py")) + glob.glob(os.path.join(ROOT, "ui*.py"))
                   + [os.path.join(ROOT, "webui.py")]))
HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
FONT = re.compile(r"(?:font-family|fontFamily)\s*[:=]\s*['\"]?([^;}`]+?)['\"]?\s*(?:[;}`]|$)", re.M)
FONTSH = re.compile(r"\bfont\s*:\s*[^;}`]*?[\d.]+(?:px|rem|em|%)(?:/[\d.]+(?:px|rem|em)?)?\s+([^;}`]+?)\s*(?:[;}`]|$)", re.M)
RGBA = re.compile(r"rgba?\([^)]*\)")

def norm(h):
    h = h.lower()
    if len(h) in (4, 5):
        h = "#" + "".join(c * 2 for c in h[1:])
    return h

per, allhex, allfont, allrgb, fams = {}, collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
for f in files:
    src = open(f, encoding="utf-8").read()
    hx = [norm(m) for m in HEX.findall(src)]
    fo = [" ".join(m.split()).rstrip(" ,") for m in FONT.findall(src) + FONTSH.findall(src)]
    rg = [m.replace(" ", "") for m in RGBA.findall(src)]
    per[os.path.basename(f)] = (len(set(hx)), len(set(fo)), len(set(rg)))
    allhex.update(hx); allfont.update(fo); allrgb.update(rg)
    for v in fo:
        first = v.split(",")[0].strip().strip("'\"").lower()
        fams[first] += 1

print("Fájlok:", len(files))
print("Különböző hex szín (normalizálva):", len(allhex))
print("Különböző rgb()/rgba() érték:", len(allrgb))
print("Különböző font-family érték:", len(allfont))
print("Különböző első betűcsalád (inherit nélkül):", len([k for k in fams if k != "inherit"]))
print("Első betűcsalád szerint:", ", ".join(f"{k} ({v})" for k, v in fams.most_common()))
print()
print(f"{'fájl':<16} {'hex':>5} {'font':>5} {'rgba':>5}")
for k, (a, b, c) in per.items():
    print(f"{k:<16} {a:>5} {b:>5} {c:>5}")
print()
print("Leggyakoribb 15 hex:", ", ".join(f"{k}×{v}" for k, v in allhex.most_common(15)))
