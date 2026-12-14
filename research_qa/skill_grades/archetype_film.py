"""Blind Big 12 pilot. Keep both review sheets and the answer key private."""
from pathlib import Path
import sys,json
import pandas as pd
from archetype_v02 import NAMES,EMPTY

FIELDS=['primary','secondary','creation','scoring_guard','connector','facilitating_big']
OPTIONS=[NAMES+[EMPTY],NAMES+['None',EMPTY],['Primary creator','Secondary creator','Off ball',EMPTY]]+[['Yes','No',EMPTY]]*3


def sample(d):
    grades=pd.read_json(d/'roles02.private.json',orient='index')
    x=pd.read_json(d/'roles12.json',orient='index')
    conf=json.loads((d/'team.json').read_text())['teams']['2026']
    r=json.loads((d/'baydata/data/roster_2027_advanced.json').read_text())
    roster=pd.DataFrame({str(i)+':'+str(t):[n,r['teams'][str(t)]] for i,n,t,*_ in r['players']
        if str(t)!='2306' and conf.get(str(t),{}).get('conference')=='Big 12'},index=['player','team']).T
    p=roster.join(grades).join(x[['min','handoff']]).sort_values('min',ascending=False)
    p=p[(p['min']>=80)&(p.primary!=EMPTY)]
    selected=[]
    for tag in ['Cutter','Offensive rebounder']:
        selected.append((p.primary==tag)|(p.secondary==tag))
    masks=selected+[p.connector,p.facilitating_big,p.scoring_guard,p.creation=='Primary creator',
          p.creation=='Secondary creator',p.handoff>=10,p.primary=='Movement shooter',
          p.primary=='Roll screener',p.primary=='Spot-up spacer',p['min']<150]
    ids=[]
    for mask in masks:
        sub=p[mask&~p.index.isin(ids)]
        assert len(sub)
        ids.append(sub.index[0])
    key=p.loc[ids].sample(frac=1,random_state=1214).copy()
    key.index=[f'B{i:02}' for i in range(1,13)]
    key['secondary']=key.secondary.replace('','None')
    for col in FIELDS[3:]:
        key[col]=key[col].map({True:'Yes',False:'No'})
    sheet=key[['player','team']].copy()
    for col in FIELDS+['film_reference','notes']:
        sheet[col]=''
    return key[FIELDS],sheet


def compare(key,review):
    if not review.index.is_unique or set(review.index)!=set(key.index):
        raise ValueError('Missing or duplicate case IDs')
    review=review.loc[key.index]
    for k,valid in zip(FIELDS,OPTIONS):
        if not review[k].isin(valid).all():
            raise ValueError('Incomplete or invalid '+k)
    if ((review.primary==review.secondary)&(review.primary!=EMPTY)).any():
        raise ValueError('Duplicate roles')
    for k in FIELDS:
        ok=(review[k]!=EMPTY)&(key[k]!=EMPTY)
        print(k,'matched / reviewed',int((ok&(review[k]==key[k])).sum()),int(ok.sum()))
    ok=(review.primary!=EMPTY)&(key.primary!=EMPTY)
    print('staff primary in model top two',int((ok&((review.primary==key.primary)|(review.primary==key.secondary))).sum()),int(ok.sum()))


if __name__=='__main__':
    d=Path(sys.argv[1])
    key,sheet=sample(d)
    if len(sys.argv)==2:
        sheet.to_csv(d/'blind_review.csv',mode='x',index_label='case')
    else:
        review=pd.read_csv(sys.argv[2],index_col='case',keep_default_na=False)
        if not sheet[['player','team']].equals(review.reindex(sheet.index)[['player','team']]):
            raise ValueError('Review roster mismatch')
        compare(key,review)
