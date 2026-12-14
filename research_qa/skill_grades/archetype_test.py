"""Run with private archive directory as the only argument."""
from archetypes import load, fit, classify, responsibility, EMPTY, MATCH
from pathlib import Path
import sys

d=Path(sys.argv[1])
old,new=[load(d/('roles'+s+'.json')) for s in ('10','12')]
model=fit(old)
labels,weights=classify(new,model)
assert len(labels)==5587 and (weights>=0).all()
assert ((labels.offense==EMPTY)==(weights.sum(axis=1)==0)).all()
missing=new.copy()
missing[MATCH]=float('nan')
assert classify(missing,model)[0].defense.eq(EMPTY).all()
missing=new.copy()
missing['min']=0
assert (classify(missing,model)[0][['offense','defense']]==EMPTY).all().all()
blank=new.copy()
blank['handler']=float('nan')
assert responsibility(blank,old).eq(EMPTY).all()
assert not classify(blank,model)[0].offense.eq('Ball-screen organizer').any()
changed=new.assign(shooting=100,perimeter=0,points=999)
assert labels.equals(classify(changed,model)[0])
assert responsibility(new,old).sort_index().equals(responsibility(new.iloc[::-1],old).sort_index())
print('Role safety checks passed')
