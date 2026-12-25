"""Fejlesztői kapcsolat: a kérések kijutnak a Claude Code-hoz, a válasza visszajön, és Alfréd magától semmit nem indít el."""

import json
import os
import subprocess
import sys
from unittest import mock

from alfred import fejlesztes
from alfred.ertelmezo import ert
from tesztek.segitseg import Alap


class Fejlesztes(Alap):
    def test_keres_valasz_kor(self):
        m = self.mag()
        self.assertIn("1. Legyen nagyobb a gomb", self.kerdez(m, "fejlesztés: legyen nagyobb a gomb")["szoveg"])
        self.assertIn("1. [vár] Legyen nagyobb a gomb", fejlesztes.kiir(self.mappa))
        self.assertIn("dolgozik rajta", fejlesztes.valaszol(self.mappa, "1", "folyamatban", "nézem"))
        fejlesztes.atvesz(m)
        self.assertEqual(fejlesztes.keresek(m)[0]["valasz"], "nézem")
        fejlesztes.valaszol(self.mappa, "1", "kesz", "56 képpont lett")
        self.assertEqual(fejlesztes.atvesz(m), 1)
        self.assertEqual(fejlesztes.atvesz(m), 0, "egy válasz egyszer számít")
        self.assertIn("56 képpont", m.tar.sor("SELECT szoveg FROM uzenet ORDER BY id DESC")["szoveg"])
        self.assertIn("Nincs nyitott", fejlesztes.kiir(self.mappa))

    def test_hibas_valasz_nem_ront_el_semmit(self):
        m = self.mag()
        self.kerdez(m, "fejlesztés: valami jó")
        ide = self.mappa / "fejlesztes" / "valasz"
        ide.mkdir()
        (ide / "1.json").write_text("nem json", encoding="utf-8")
        (ide / "99.json").write_text(json.dumps({"allapot": "kesz", "szoveg": "x"}), encoding="utf-8")
        self.assertEqual(fejlesztes.atvesz(m), 0)
        self.assertEqual(fejlesztes.keresek(m)[0]["allapot"], "uj")
        self.assertEqual([f.name for f in ide.iterdir()], ["1.hibas"])
        for rossz in (("x", "kesz"), ("1", "uj"), ("1", "nincs")):
            with self.assertRaises(ValueError):
                fejlesztes.valaszol(self.mappa, *rossz, "")

    def test_parancssorbol(self):
        m = self.mag()
        self.kerdez(m, "fejlesztési kérés, legyen sötét mód")
        env = {**os.environ, "ALFRED_ADAT": str(self.mappa / "proba"), "ALFRED_KERESEK": str(self.mappa), "PYTHONUTF8": "1"}
        (self.mappa / "proba").mkdir()
        fut = lambda *a: subprocess.run([sys.executable, "-m", "alfred", *a], env=env, capture_output=True, encoding="utf-8", timeout=30)  # noqa: E731
        self.assertIn("Legyen sötét mód", fut("--keresek").stdout)
        self.assertEqual(fut("--keres", "1", "kerdes", "Mindenhol, vagy csak a naptárban?").returncode, 0)
        self.assertEqual(fut("--keres", "1", "butasag", "x").returncode, 1)
        fejlesztes.atvesz(m)
        self.assertEqual(fejlesztes.keresek(m)[0]["allapot"], "kerdes")

    def _mappa(self):
        d = self.mappa.resolve() / "fejl"
        (d / ".git").mkdir(parents=True)
        for f in ("CLAUDE.md", "fejlesztes.cmd"):
            (d / f).write_text("x", encoding="utf-8")
        return d

    def test_inditas_csak_kesz_mappaval_es_jovahagyassal(self):
        m = self.mag()
        m.agy.claude.parancs = lambda: "claude"
        with mock.patch.object(fejlesztes.sys, "platform", "win32"), mock.patch.object(fejlesztes.subprocess, "Popen") as p:
            self.assertFalse(m.gombbol("fejlesztes.indit", {}, "telefon")["jo"])
            d = self._mappa()
            fejlesztes.beallit(self.mappa, str(d))
            v = m.gombbol("fejlesztes.indit", {}, "telefon")
            p.assert_not_called()
            self.assertIn(str(d), m.kapu.varok()[0]["leiras"])
            self.assertTrue(m.engedelyez(v["engedely"])[0])
            p.assert_called_once()
            self.assertEqual(p.call_args.args[0], ["cmd.exe", "/c", "fejlesztes.cmd"])
            self.assertNotIn("ANTHROPIC_API_KEY", p.call_args.kwargs["env"])

    def test_a_felulet_nem_allithatja_a_mappat(self):
        m = self.mag()
        m.b.modosit({"fejleszto_mappa": "C:/barmi"})
        self.assertFalse(hasattr(m.b, "fejleszto_mappa"))
        self.assertIsNone(fejlesztes.fejleszto_mappa(m))

    def test_kezi_lezaras_es_ujranyitas(self):
        m = self.mag()
        self.kerdez(m, "fejlesztés: nagyobb gomb")
        self.assertTrue(m.gombbol("fejlesztes.lezar", {"id": 1}, "telefon")["jo"])
        self.assertIn("Nincs nyitott", fejlesztes.kiir(self.mappa))
        m.gombbol("fejlesztes.lezar", {"id": 1, "ujra": True}, "telefon")
        self.assertIn("nagyobb gomb", fejlesztes.kiir(self.mappa).lower())
        self.assertFalse(m.gombbol("fejlesztes.lezar", {"id": 9}, "telefon")["jo"])

    def test_torles_jovahagyassal(self):
        m = self.mag()
        self.kerdez(m, "fejlesztés: rossz ötlet")
        v = m.gombbol("fejlesztes.torol", {"id": 1}, "gep")
        self.assertEqual(len(fejlesztes.keresek(m)), 1)
        m.engedelyez(v["engedely"])
        self.assertEqual(fejlesztes.keresek(m), [])

    def test_hasonlo_de_nem_parancs(self):
        for s in ("Hogyan áll a fejlesztés?", "A fejlesztés sokba kerül", "Mennyi idő a ház fejlesztése?"):
            self.assertIsNone(ert(s), s)
        self.assertEqual(ert("mutasd a fejlesztési listát").eszkoz, "fejlesztes.lista")
