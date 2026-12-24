import importlib
import inspect
import pkgutil
import subprocess
import unittest

import alfred
from alfred import spawn


class LateBoundSubprocess(unittest.TestCase):
    """8.06: Windowson az önellenőrzés valódi „excel”-t indított, mert a PC a Popen-t importáláskor kötötte meg."""

    def test_no_import_time_bound_subprocess_defaults(self):
        bad = []
        for m in pkgutil.iter_modules(alfred.__path__):
            try:
                mod = importlib.import_module("alfred." + m.name)
            except Exception:
                continue
            for _, obj in inspect.getmembers(mod):
                fns = [obj] if inspect.isfunction(obj) else \
                    [f for _, f in inspect.getmembers(obj, inspect.isfunction)] if inspect.isclass(obj) else []
                for f in fns:
                    for d in (f.__defaults__ or ()) + tuple((f.__kwdefaults__ or {}).values()):
                        if d is subprocess.Popen or d is subprocess.run:
                            bad.append(f"{m.name}.{f.__qualname__}")
        self.assertEqual(sorted(set(bad)), [])

    def test_spawn_follows_runtime_patch(self):
        calls = []
        orig = subprocess.Popen
        subprocess.Popen = lambda *a, **k: calls.append(a) or "blokk"
        try:
            self.assertEqual(spawn.popen(["excel"]), "blokk")
        finally:
            subprocess.Popen = orig
        self.assertEqual(calls, [(["excel"],)])

    def test_pc_in_selfcheck_sandbox_cannot_start_programs(self):
        from alfred.pccontrol import PC
        from alfred.selfcheck import sandbox
        pc = PC(is_windows=True, home="/nincs")
        with sandbox():
            with self.assertRaises(Exception) as cm:
                pc.open_app("excel")
        self.assertNotIsInstance(cm.exception, FileNotFoundError)


if __name__ == "__main__":
    unittest.main()
