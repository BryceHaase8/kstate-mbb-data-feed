import unittest
from scrape_d2 import *

def fixture():
    p=dict(gp=9,gs=9,minutes=297,fgm=62,fga=133,fg3m=33,fg3a=71,ftm=40,fta=47,pts=197,oreb=2,dreb=27,reb=29,pf=24,ast=46,tov=14,stl=27,blk=1)
    team={k:0 for k in STATS};team.update(gp=9,oreb=21,dreb=19,reb=40,tov=3)
    total={k:p[k]+team[k] for k in ADD};total.update(gp=9,gs=None)
    def cells(d):return ''.join(f'<td data-label="{l}">{d.get(k) if d.get(k) is not None else ""}</td>' for l,k in LABELS.items())
    return '<table><caption>Overall Individual Statistics</caption><tbody><tr><td>14</td><td><a data-player-id="9742">Bachelor, Jack</a><button>14 Bachelor, Jack</button></td>'+cells(p)+'</tr><tr><td>TM</td><td>Team</td>'+cells(team)+'</tr></tbody><tfoot><tr><td></td><td>Total</td>'+cells(total)+'</tr></tfoot></table>'
def roster():
    return parse_roster("""<li class="sidearm-roster-player" data-player-id="9742"><div class="sidearm-roster-player-name"><h3><a href="/bio/9742">Jack Bachelor</a></h3></div><span class="sidearm-roster-player-height">6'3"</span><span class="sidearm-roster-player-weight">180 lbs</span><span class="sidearm-roster-player-position-long-short">Guard</span></li><li class="sidearm-roster-player" data-player-id="999"><div class="sidearm-roster-player-name"><h3><a href="/bio/999">Unplayed Player</a></h3></div></li>""",'https://example.org')
class Test(unittest.TestCase):
    def test_reconcile(self):
        p,t=parse_stats(fixture());self.assertEqual(len(p),1);self.assertEqual(t['team']['reb'],69)
    def test_real_sidearm_ft_label(self):
        html=fixture().replace('data-label="FTM"','data-label="FT"',2)
        p,t=parse_stats(html);self.assertEqual(p[0]['ftm'],40);self.assertEqual(t['team']['ftm'],40)
    def test_split_rows(self):
        p,_=parse_stats(fixture())
        a={**p[0],'gp':4,'gs':3}
        b={**p[0],'gp':5,'gs':4,'minutes':10,'fgm':1,'fga':2,'fg3m':0,'fg3a':0,'ftm':0,'fta':0,'pts':2}
        merged=combine_split_rows([a,b],9)[0]
        self.assertEqual(merged['pts'],199);self.assertEqual(merged['minutes'],307)
        self.assertEqual(merged['source_gp_sum'],9);self.assertIsNone(merged['gp'])
        self.assertEqual(merged['source_row_count'],2)
        self.assertIsNone(enrich(merged)['pts_pg'])
    def test_split_rows_reject_ambiguous(self):
        p,_=parse_stats(fixture())
        a={**p[0],'gp':4,'gs':3}
        with self.assertRaises(ValueError):combine_split_rows([a,a],9)
        with self.assertRaises(ValueError):combine_split_rows([a,{**a,'name':'Other Person','minutes':4}],9)
        with self.assertRaises(ValueError):combine_split_rows([a,{**a,'gp':8,'minutes':4}],9)
    def test_nextgen_stats(self):
        p,t=parse_stats(fixture())
        def row(d,first,second):
            values=['']*len(NEXTGEN_HEADERS)
            values[:2]=[first,second]
            for i,label in NEXTGEN_MAP.items():
                v=d.get(LABELS[label])
                values[i]='' if v is None else str(v)
            return '<tr>'+''.join('<td>'+v+'</td>' for v in values)+'</tr>'
        team={k:t['team'][k]-p[0][k] for k in ADD};team.update(gp=9,gs=0)
        body=row(p[0],'14','<a href="/sports/mens-basketball/roster/jack/9742">Bachelor, Jack</a>')+row(team,'TM','Team')
        html='<table><thead><tr>'+''.join('<th>'+h+'</th>' for h in NEXTGEN_HEADERS)+'</tr></thead><tbody>'+body+'</tbody><tfoot>'+row(t['team'],'Total','')+row(t['team'],'Opponents','')+'</tfoot></table>'
        players,totals=parse_stats(html)
        self.assertEqual(players[0]['player_source_id'],'9742')
        self.assertEqual(players[0]['pts'],197)
        self.assertEqual(totals['team']['reb'],69)
        with self.assertRaises(ValueError):parse_stats(html.replace('>197<','>198<',1))
    def test_nextgen_roster(self):
        html="""<li data-test-id="roster-view-type-list__list-item"><a data-test-id="s-person-details__personal-single-line-person-link" href="/sports/mens-basketball/roster/jack/9742"><h3>Jack Bachelor</h3></a><span data-test-id="s-person-details__bio-stats-person-position-short"><span class="sr-only">Position</span>G</span><span data-test-id="s-person-details__bio-stats-person-title"><span class="sr-only">Academic Year</span>Sr.</span><span data-test-id="s-person-details__bio-stats-person-season"><span class="sr-only">Height</span>6' 3''</span><span class="s-stamp__text"><span class="sr-only">Jersey Number</span>14</span></li>"""
        r=parse_roster(html,'https://example.org')[0]
        self.assertEqual((r['player_source_id'],r['position'],r['height_in'],r['class'],r['jersey']),('9742','G',75,'Sr.','14'))
    def test_reject_corrupt(self):
        with self.assertRaises(ValueError):parse_stats(fixture().replace('>197<','>198<',1))
    def test_roster(self):
        r=roster()[0];self.assertEqual((r['height_in'],r['weight_lb'],r['position'],r['player_source_id']),(75,180,'Guard','9742'))
    def test_join(self):
        p,_=parse_stats(fixture());out=join(p,roster());self.assertEqual(out[0]['roster_match'],'id');self.assertEqual(out[1]['stats_status'],'not_reported');self.assertIsNone(out[1]['gp'])
    def test_missing(self):
        self.assertIsNone(number(''));self.assertIsNone(ratio(0,0));self.assertIsNone(weight(''))
    def test_derived(self):
        p=join(parse_stats(fixture())[0],roster())[0];self.assertEqual(p['fg2m'],29);self.assertAlmostEqual(p['efg_pct'],78.5/133,places=5)
if __name__=='__main__':unittest.main()
