from unittest import TestCase
from tempfile import TemporaryDirectory
from impact_stage import Path,stage,json


class StageTests(TestCase):
    def test_hold_last_valid(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'stage.json'
            good = dict(status='research-only',through='2026-12-23',players={'1:1':[[1,1,2],None]})
            stage(path,good)
            for change in [dict(status='live'),dict(through='2026-12-22'),
                           dict(players={}),dict(players={'a':float('nan')})]:
                with self.assertRaises(ValueError):
                    stage(path,good|change)
                self.assertEqual(json.loads(path.read_text()),good)
