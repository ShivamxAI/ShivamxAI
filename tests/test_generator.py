import importlib.util
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("generator", ROOT/"scripts/generate_profile.py")
generator=importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)
SVG="{http://www.w3.org/2000/svg}"


class ProfileAssetsTests(unittest.TestCase):
    def setUp(self):
        self.calendar={"totalContributions":6, "weeks":[{"contributionDays":[
            {"date":"2026-12-27","weekday":0,"contributionCount":2},
            {"date":"2026-12-28","weekday":1,"contributionCount":3},
            {"date":"2026-12-29","weekday":2,"contributionCount":1},
            {"date":"2026-12-30","weekday":3,"contributionCount":0}
        ]}]}
        self.data={"repos":2,"stars":5,"forks":1,"followers":3,
                   "languages":{"Python":75,"TypeScript":25},
                   "calendar":self.calendar}

    def test_streaks(self):
        self.assertEqual(generator.streaks(self.calendar["weeks"]),(3,3))

    def test_stats(self):
        doc=ET.fromstring(generator.stats_svg(self.data,"2026-12-31"))
        self.assertEqual(doc.tag, SVG+"svg")
        texts=" ".join(doc.itertext())
        self.assertIn("Python", texts)
        self.assertIn("75.0%", texts)
        self.assertIn("3 days", texts)

    def test_snake(self):
        doc=ET.fromstring(generator.snake_svg(self.calendar,"2026-12-31"))
        self.assertGreater(len(doc.findall(".//"+SVG+"animate")), 10)
        self.assertIn("6 visible contributions", " ".join(doc.itertext()))

    def test_empty_calendar(self):
        doc=ET.fromstring(generator.snake_svg({"weeks":[],"totalContributions":0},"2026-12-31"))
        self.assertIn("No visible contribution calendar", " ".join(doc.itertext()))

    def test_local_images(self):
        readme=(ROOT/"README.md").read_text()
        refs=re.findall(r'src="([^"]+)"|!\[[^\]]*\]\(([^)]+)\)', readme)
        self.assertGreaterEqual(len(refs), 8)
        for pair in refs:
            path=next(x for x in pair if x)
            self.assertTrue(path.startswith("assets/"),path)
            ET.parse(ROOT/path)


if __name__=="__main__":
    unittest.main()
