from unittest import TestCase
from impact_rank import leaderboard,validate


class RankTests(TestCase):
    def test_ties(self):
        r=leaderboard({'1:1':[1,0,1],'2:2':[1,1,2],'3:3':[0,1,1]})
        self.assertEqual(r['1:1'][3:6],[1,3,2])
        self.assertEqual(r['1:1'][6:],[66.7,16.7,33.3])
        self.assertEqual(r['2:2'][8],83.3)

    def test_invalid(self):
        for data in [{},{'1:2':[0,0,3]},{'1:1':[1,1,2],'1:2':[1,1,2]},
                     {'a:b':[0,0,0]},{'1:1':[float('nan'),0,0]}]:
            with self.assertRaises(ValueError):
                leaderboard(data)

    def test_publication_gate(self):
        rows=leaderboard({f'{i}:10':[0,0,0] for i in range(5000)})
        doc=dict(schema=1,season=2027,through='2026-12-23',synergySnapshot='2026-12-22',
                 model='current-v4-rc2',pool='active',count=5000,players=rows)
        validate(doc)
        for change in [dict(through='2026-12-24'),dict(count=5500),dict(synergySnapshot='2026-12-23')]:
            with self.assertRaises(ValueError):
                validate(doc,doc|change)
        rows['0:10'][3]=2
        with self.assertRaises(ValueError):
            validate(doc)
