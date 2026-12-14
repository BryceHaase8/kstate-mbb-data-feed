from archetype_v03 import *
from pandas.testing import assert_frame_equal

cases=pd.DataFrame([
    [79,25,0,0],[80,24,0,0],[80,25,0,0],[80,25,None,0],
    [80,15,15,0],[80,10,10,10],[80,20,14,14],[80,20,13,0]
],columns=['min',*MATCH])
m=matchups(cases)
assert list(m.defense)==[EMPTY,EMPTY,'guard',EMPTY,'guard / wing','guard / wing / big','guard','guard']
assert list(m.alternate)==['']*6+['wing / big','']
old,new,pos=load_inputs(Path(sys.argv[1]))
model=freeze(old)
r=score(new,pos,model)
assert len(r)==len(pos) and r.index.is_unique
assert_frame_equal(r,score(new.iloc[::-1].assign(skill_grade=99),pos,model).sort_index())
assert {'Cutter','Offensive rebounder'}<=set(r.primary)
assert not r.primary.str.contains('handoff',case=False).any()
assert score(new.assign(screensFaced=float('nan')),pos,model).frequent_screens.isna().all()
zero=score(new.assign(min=0),pos,model)
assert (zero[['primary','defense']]==EMPTY).all().all()
print('Role checks passed')
