import unittest
from boxscore_recovery import parse_box,box_values,BOX_HEAD
from scrape_d2 import ADD,STATS,combine_split_rows
def row(values,tag='td'):
    return '<tr>'+''.join(f'<{tag}>{v}</{tag}>' for v in values)+'</tr>'
def table(name,legacy=False):
    p=['1','Test, Player','*','40','2-4','1-2','1-1','1-2','3','2','1','2','0','1','6']
    tm=['TM','Team','','0','0-0','0-0','0-0','1-2','3','0','0','1','0','0','0']
    total=['Totals','','','40','2-4','1-2','1-1','2-4','6','2','1','3','0','1','6']
    if legacy:total[:2]=['','Totals']
    head=BOX_HEAD+['pts']
    if legacy:head=['##']+head[1:]
    return '<table>'+('<caption>'+name+' 6</caption>' if legacy else '')+'<thead>'+row(head,'th')+'</thead><tbody>'+row(p)+row(tm)+'</tbody><tfoot>'+row(total)+'</tfoot></table>'
class TestBox(unittest.TestCase):
    def test_nextgen_box(self):
        score='<table aria-label="Game scoreboard"><tbody>'+row(['School A','6'])+row(['School B','6'])+'</tbody></table>'
        t,o,team,p=parse_box(score+table('School A')+table('School B'),'School B')
        self.assertEqual((team['reb'],team['tov'],t['pts'],p[0]['name']),(3,1,6,'Player Test'))
        with self.assertRaises(ValueError):parse_box(score+table('School A')+table('School B'),'Other')
        with self.assertRaises(ValueError):parse_box(score+table('School A').replace('2-4','2-5',1)+table('School B'),'School B')
    def test_legacy_box(self):
        t,o,team,p=parse_box(table('School A',True)+table('School B',True),'School A')
        self.assertEqual(team['oreb'],1)
        self.assertEqual(p[0]['name'],'Player Test')
    def test_split_game_counts(self):
        p={k:0 for k in STATS};p.update(name='Player Test',player_source_id='1',gp=3,gs=1,minutes=20)
        q={**p,'minutes':10,'gp':1,'gs':0}
        g={**p,'gp':1,'gs':1,'minutes':15}
        h={**g,'gs':0}
        result=combine_split_rows([p,q],2,[[g],[h]])[0]
        self.assertEqual((result['gp'],result['gs'],result['minutes']),(2,1,30))
        with self.assertRaises(ValueError):combine_split_rows([p,q],2,[[g]])
if __name__=='__main__':unittest.main()
