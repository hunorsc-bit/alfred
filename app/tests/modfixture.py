"""Tesztmodul a test_m2_modulok-hoz: két eszköz, az egyik ír, a másik hálózatot kérne."""


def load(ctx):
    from alfred.tools import Tool

    def rd(net=""):
        if net:
            ctx.require("network")
        return {"text": "ok"}
    ctx.tb.add(Tool("proba.read", "próba olvasás", "read", {"net": (str, False)}, rd))
    ctx.tb.add(Tool("proba.write", "próba írás", "write", {"v": (str, True)}, lambda v: {"text": v}))
