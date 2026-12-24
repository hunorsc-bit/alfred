"""Modell-útválasztás feladattípus szerint (W2.14): gyors / normál / nagy / beágyazó; tartalék; online csak engedéllyel.

Szabály (A49, A55): a 4B az alap (gyors, a GPU-n 30 tok/s); a 8B csak ha a beállítás engedi ÉS elég a szabad RAM
(Power Manager); játék/alacsony akku alatt egyik sem; online AI csak kifejezett engedéllyel és pénzügyi adat nélkül.
A választás szöveg és adat – a hívó dönt, hogy használja-e; itt nincs hálózati hívás.
"""
CLASSES = ("quick", "normal", "big", "embed")
DEFAULTS = {"quick": "qwen3:4b", "normal": "qwen3:4b", "big": "qwen3:8b", "embed": "nomic-embed-text"}
TASK_CLASS = {          # feladattípus -> osztály
    "route": "quick", "chat": "normal", "brief": "quick", "rewrite": "normal", "summary": "normal",
    "research": "big", "code": "big", "embed": "embed",
}


class ModelRouter:
    def __init__(self, settings, power=None, llm=None, installed=None):
        self.settings, self.power, self.llm = settings, power, llm
        self.installed = installed            # fn() -> list[str] | None

    def name(self, cls: str) -> str:
        v = ""
        try:
            v = self.settings.get(f"model.{cls}")
        except Exception:
            pass
        return v or DEFAULTS[cls]

    def choose(self, task: str, finance: bool = False, want_online: bool = False) -> dict:
        cls = TASK_CLASS.get(task, "normal")
        pol = self.power.policy() if self.power else {"model_allowed": True, "big_model_allowed": True}
        why = []
        if finance:                                    # pénzügyi adat: soha külső AI
            want_online = False
            why.append("pénzügyi adat: csak helyi modell")
        if cls != "embed" and not pol.get("model_allowed", True):
            return {"class": cls, "model": None, "online": False, "local": False,
                    "why": ["a modell most tiltott (" + str(pol.get("reason", "")) + "): csak szabályalapú parancsok"]}
        if cls == "big" and not pol.get("big_model_allowed", False):
            why.append("nagy modell most nem engedett (beállítás vagy kevés RAM) → normál modell")
            cls = "normal"
        model = self.name(cls)
        have = None
        try:
            have = self.installed() if self.installed else None
        except Exception:
            have = None
        if have is not None and model not in have:
            alt = next((self.name(c) for c in ("normal", "quick") if self.name(c) in have), None)
            if alt:
                why.append(f"{model} nincs telepítve → {alt}")
                model = alt
        online = bool(want_online and self.settings.flag("model.online") and not finance)
        if want_online and not online and not finance:
            why.append("online AI nincs engedélyezve")
        return {"class": cls, "model": model, "online": online, "local": True, "why": why}

    def table(self) -> list:
        return [{"class": c, "model": self.name(c)} for c in CLASSES]
