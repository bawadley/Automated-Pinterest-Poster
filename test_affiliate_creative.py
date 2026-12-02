import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
from PIL import Image
from affiliate_creative import copy_for, render_product, STYLES, TEMPLATES, choose_style, choose_template

class CreativeTests(unittest.TestCase):
    def test_copy(self):
        p = SimpleNamespace(title="PLA filament 2.85mm", condition="New")
        for style in STYLES:
            title, desc = copy_for(p, style)
            self.assertIn("2.85mm", title)
            self.assertNotIn("1.75", title + desc)
            self.assertLessEqual(len(title), 100)
            self.assertLessEqual(len(desc), 500)
            self.assertIn("Affiliate link", desc)

    def test_no_inferred_fitment(self):
        p = SimpleNamespace(title="Unbranded carburetor", condition="Used", search_category="Honda CB750")
        for style in STYLES:
            title, desc = copy_for(p, style)
            self.assertNotIn("CB750", title + desc)
            self.assertNotIn("Honda", title + desc)

    def test_render(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "source.png"
            Image.new("RGB", (1200, 450), "blue").save(src)
            for style in STYLES:
                for template in TEMPLATES:
                    dest = Path(directory) / f"{style}_{template}.jpg"
                    render_product(src, dest, "Example 3D Printer Filament", style, template)
                    with Image.open(dest) as im:
                        self.assertEqual(im.size, (1000, 1500))

    def test_stable_choices(self):
        self.assertEqual(choose_style("123"), choose_style("123"))
        self.assertEqual(choose_template("123"), choose_template("123"))

if __name__ == "__main__":
    unittest.main()
