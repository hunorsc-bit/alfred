"""Power Manager + modellkezelő (W1.6): töltés / akku / alacsony akku / játék állapotból szabályt számol.

Táblázat (főterv 4. pont): töltőn normál keep_alive; akkun rövid; akku < küszöb: modell kiürül, csak szabályalapú
parancsok; játék / teljes képernyő: modell azonnal kiürül és nem töltődik vissza, háttérmunka szünetel.
A 8B (nagy) modell csak kérésre és elég szabad RAM mellett (A49: >= ~7,5 GB).
"""
GIB = 1024 ** 3
BIG_MODEL_MIN_FREE = 7.5 * GIB


class Policy(dict):
    """state, keep_alive (str|None), model_allowed, big_model_allowed, background_ok, animation, notify, reason"""


class PowerManager:
    def __init__(self, port, settings, llm=None, bus=None, on_state=None):
        self.port, self.settings, self.llm, self.bus = port, settings, llm, bus
        self.last = None
        self.unloaded_for = None       # melyik állapot miatt ürítettük ki a modellt (ne ismételjük)

    def policy(self) -> Policy:
        pw = self.port.power()
        us = self.port.user_state()
        ac, pct = pw.get("ac"), pw.get("battery_pct")
        low = int(self.settings.get("power.low_battery"))
        mem = self.port.memory()
        free = mem["available"] if mem else None
        big_ok = self.settings.flag("power.allow_big_model") and free is not None and free >= BIG_MODEL_MIN_FREE
        if us in ("game", "fullscreen", "presentation") and self.settings.flag("notify.game"):
            return Policy(state="game", keep_alive="0", model_allowed=False, big_model_allowed=False,
                          background_ok=False, animation="off", notify="held", reason="játék / teljes képernyő")
        if ac is False and pct is not None and pct < low:
            return Policy(state="low_battery", keep_alive="0", model_allowed=False, big_model_allowed=False,
                          background_ok=False, animation="off", notify="critical_only",
                          reason=f"akku {pct}% < {low}%")
        if ac is False:
            return Policy(state="battery", keep_alive=f"{self.settings.get('power.keepalive.battery')}m",
                          model_allowed=True, big_model_allowed=False, background_ok=True, animation="eco",
                          notify="quiet", reason="akkun")
        return Policy(state="ac" if ac else "unknown", keep_alive=f"{self.settings.get('power.keepalive.ac')}m",
                      model_allowed=True, big_model_allowed=big_ok, background_ok=True, animation="full",
                      notify="normal", reason="töltőn" if ac else "ismeretlen tápellátás: töltőn feltételezve")

    def apply(self) -> Policy:
        """Kiszámolja és érvényesíti: keep_alive az LLM-kliensen, kiürítés ha tiltott. Állapotváltáskor esemény."""
        p = self.policy()
        if self.llm is not None:
            self.llm.keep_alive = p["keep_alive"]
            if not p["model_allowed"] and self.unloaded_for != p["state"]:
                try:
                    self.llm.unload()
                finally:
                    self.unloaded_for = p["state"]
            elif p["model_allowed"]:
                self.unloaded_for = None
        if self.bus and (self.last is None or self.last["state"] != p["state"]):
            self.bus.publish("power.state", state=p["state"], reason=p["reason"])
        self.last = p
        return p
