"""Check guide text against the same fixtures used for actual survival gameplay."""
import unittest

from jei_handbook import pages
from smoke import TIERS
from test_survival_upgrades import ROUTES


class Handbook(unittest.TestCase):
    def test_registry(self):
        content = pages()
        self.assertEqual(len(content), 43)
        for item, (section, lines) in content.items():
            self.assertEqual(len(lines), 3, item)
            self.assertTrue(section and all(title and text for title, text in lines), item)
            self.assertTrue(all(len(text) <= 78 for title, text in lines), item)

    def test_tiers(self):
        content = pages()
        rates = (40, 40, 100, 160, 240, 320, 360, 500, 1000, 2000, 2000, 3000, 5000)
        for i, (tier, duration, batch) in enumerate(TIERS):
            fields = dict(content[tier + "_furnace"][1])
            self.assertTrue(fields["Smelting"].startswith(str(duration) + " tick"))
            self.assertIn(f"Up to {batch} per batch", fields["Smelting"])
            self.assertIn(f"{rates[i]:,} FE per tick", fields["Generator"])
            lanes, storage = (2, 80000) if i < 2 else (4, 200000) if i < 4 else (6, 1000000)
            self.assertEqual(fields["Factory"], f"{lanes} parallel lanes. Stores {storage:,} FE.")

    def test_all_upgrade_paths(self):
        content = pages()
        self.assertEqual(len(ROUTES), 16)
        for suffix, source, target in ROUTES:
            fields = dict(content["upgrade_" + suffix][1])
            self.assertEqual(fields["Start with"], (source or "vanilla").title() + " Furnace")
            self.assertEqual(fields["Result"], target.title() + " Furnace")


if __name__ == "__main__":
    unittest.main()
