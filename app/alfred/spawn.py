"""Folyamatindítás késői kötéssel (8.06): a `subprocess.Popen` / `subprocess.run` a HÍVÁS pillanatában dől el.

Ha egy osztály alapértelmezett paraméterként `popen=subprocess.Popen`-t kap, az importáláskor rögzül, és a homokozó
(selfcheck) későbbi tiltása nem hat rá – így Windowson egy önellenőrzés valódi programot indíthatott („excel”).
Ezért az alapértelmezés mindenhol ez a két függvény.
"""
import subprocess


def popen(*a, **k):
    return subprocess.Popen(*a, **k)


def run(*a, **k):
    return subprocess.run(*a, **k)
