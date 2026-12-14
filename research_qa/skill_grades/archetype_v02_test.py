from archetype_film import sample,compare
from archetype_v02 import *
from contextlib import redirect_stdout
import io

d=Path(sys.argv[1])
a,b=[load(d/f'roles{i}.json') for i in [10,12]]
m=train(a)
pos=pd.Series('G',index=b.index)
p=profile(b,m,pos)
assert 'Cutter' in NAMES and 'Offensive rebounder' in NAMES
assert all('Handoff' not in k for k in NAMES)
assert not p.primary.str.contains('Handoff').any()
blank=b.copy()
blank[['postPass','screenPass','drivePass']]=np.nan
none=profile(blank,m,pos)
assert not none[['connector','facilitating_big']].any().any()
assert none.primary.equals(p.primary)
assert (profile(b.assign(min=0),m,pos).primary==EMPTY).all()
assert profile(b.assign(points=100,shooting=100),m,pos).equals(p)
key,sheet=sample(d)
assert len(sheet)==12 and sheet[key.columns].eq('').all().all()
with redirect_stdout(io.StringIO()):
    compare(key,key.copy())
try:
    compare(key,sheet)
except ValueError:
    pass
else:
    raise AssertionError('Blank sheet accepted')
sheet[['player','team']]=''
sheet.to_csv('BLIND_ROLES.csv',index_label='case')
print('Role and blind form checks passed')
