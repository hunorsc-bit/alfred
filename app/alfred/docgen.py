"""docs/ugynokok.md előállítása a valódi ügynök- és eszközlistából (kézzel nem szerkesztendő).

Használat:  cd app && python -m alfred.docgen ../docs/ugynokok.md
Hálózatot nem használ: memóriabeli tárral és hamis modellel építi fel az eszköztárat.
"""

import sys
from datetime import datetime

from . import __version__
from .roster import ROSTER

RISK = {"read": "olvas", "write": "ír", "external": "külső", "destructive": "pusztító"}


def _toolbox():
    from .llm import FakeLLM
    from .oracle import OracleToolkit
    from .store import Store
    from .tools import build_toolbox

    def clock():
        return datetime(2026, 1, 1, 9, 0)

    def no_net(*a, **k):
        raise RuntimeError("a dokumentáció-generátor nem használ hálózatot")

    store = Store(":memory:", clock)
    oracle = OracleToolkit(env={}, online=lambda: False, http_post=no_net)
    return build_toolbox(store, clock, oracle, llm=FakeLLM([]))


def _cell(s: str) -> str:
    return " ".join(str(s or "").split()).replace("|", "\\|")


def render() -> str:
    tb = _toolbox()
    tools = getattr(tb, "tools", {}) or {}
    active = [a for a in ROSTER if a.active]
    total = sum(len(a.tools) for a in ROSTER)
    out = [
        "# Ügynökök és eszközök",
        "",
        "> Ezt a fájlt az `app/alfred/docgen.py` állítja elő a `roster.py` és a `tools.py` alapján – kézzel ne szerkeszd.",
        f"> Verzió: {__version__} · {len(ROSTER)} ügynök ({len(active)} aktív) · {total} kiosztott eszköz.",
        "",
        "Kockázati szintek: **olvas** – nem változtat semmit · **ír** – helyi adatot módosít · "
        "**külső** – a gépen kívülre szól · **pusztító** – töröl vagy felülír. A nem olvasó eszköz a jóváhagyó kapun megy át.",
        "",
        "## Áttekintés",
        "",
        "| Ügynök | Terület | Szerep | Eszközök | Állapot |",
        "|---|---|---|---|---|",
    ]
    for a in ROSTER:
        state = "aktív" if a.active else "alszik"
        out.append(f"| [{_cell(a.team)}](#{a.id}) | {_cell(a.func)} | {_cell(a.role)} | {len(a.tools)} | {state} |")
    for a in ROSTER:
        out += ["", f'<a id="{a.id}"></a>', "", "## " + (a.team if a.team == a.func else f"{a.team} – {a.func}"), "", _cell(a.role), ""]
        if not a.tools:
            out.append(f"Alszik, nincs eszköze. {_cell(a.sleep_reason or '')}".rstrip())
            continue
        out += ["| Eszköz | Kockázat | Mit csinál |", "|---|---|---|"]
        for name in a.tools:
            t = tools.get(name)
            risk = RISK.get(getattr(t, "risk", ""), "–") if t else "–"
            desc = _cell(getattr(t, "description", "")) if t else "a teljes alkalmazás indításakor kötődik be"
            out.append(f"| `{name}` | {risk} | {desc} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    text = render()
    if argv:
        with open(argv[0], "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
