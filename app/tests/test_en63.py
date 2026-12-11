"""0.3: a 6.3 felület (Áttekintés, időjárás, hírtérkép) angol feliratai."""
import unittest

from alfred import newsintel, weather
from alfred.ui_en import UI_EN, EN_JS


class En63Test(unittest.TestCase):
    def test_static_labels(self):
        for k in ("Rád vár", "Teendők ma", "Időjárás", "Térkép", "Hírtérkép", "Összefoglalás", "Nincs döntés",
                  "Jó napot", "Jó estét", "Gyors gombok", "Mára nincs naptárbejegyzés."):
            self.assertIn(k, UI_EN)

    def test_weather_and_categories(self):
        for v in weather.WMO.values():
            self.assertIn(v, UI_EN)
        for v in newsintel.CAT_LABEL.values():
            self.assertIn(v, UI_EN)

    def test_router_commands_stay_hungarian(self):
        for cmd in ("frissítsd a híreket", "kövesd a híreket", "állítsd le a hírkövetést", "reggeli összefoglaló"):
            self.assertNotIn(cmd, UI_EN)

    def test_dynamic_patterns_present(self):
        for frag in ("tételből", "órája", "perce", "hír$", "szél"):
            self.assertIn(frag, EN_JS)


if __name__ == "__main__":
    unittest.main()
