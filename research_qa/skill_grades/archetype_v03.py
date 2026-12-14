"""Research-only current roles. Freeze offense and workload references on Dec 10."""
import json
from pathlib import Path
import sys
import pandas as pd
from archetype_v02 import train,profile,EMPTY
from defensive_roles import MATCH,exposure,tag_fit,tags,compare,check,fit,tag_check


def load_inputs(d):
    roster=json.loads((d/'roster.json').read_text())
    pos=pd.Series({str(i)+':'+str(t):p for i,_,t,p,*_ in roster['players']})
    assert len(pos)==len(roster['players']) and roster['rosterSeason']==2027
    def frame(day):
        x=pd.read_json(d/f'roles{day}.json',orient='index').sort_index()
        if not x.index.is_unique or set(x.index)!=set(pos.index) or (x<0).any().any():
            raise ValueError('Invalid coverage or event counts')
        return x
    return frame(10),frame(12),pos


def matchups(x):
    # Preserve exact ties as co-primary, with no artificial guard-first ordering.
    out=pd.DataFrame({'defense':EMPTY,'alternate':''},index=x.index)
    ok=(x['min']>=80)&(exposure(x)>=25)&x[MATCH].notna().all(axis=1)
    for k,counts in zip(x.index[ok],x.loc[ok,MATCH].to_numpy()):
        high=counts.max()
        first=[role for role,n in zip(MATCH,counts) if n==high]
        out.at[k,'defense']=' / '.join(first)
        if len(first)==1:
            second=max(n for n in counts if n<high)
            if second>=.7*high:
                out.at[k,'alternate']=' / '.join(role for role,n in zip(MATCH,counts) if n==second)
    return out


def freeze(old):
    return train(old),tag_fit(old)


def score(x,pos,model):
    offense,workload=model
    result=profile(x,offense,pos).join(matchups(x))
    result['frequent_screens']=tags(x,workload).screensFaced
    result.loc[result.defense==EMPTY,'frequent_screens']=None
    for tag in ['connector','facilitating_big','scoring_guard']:
        result[tag]=result[tag].astype(object)
        result.loc[result.primary==EMPTY,tag]=None
    result.loc[result.creation==EMPTY,'connector']=None
    return result


def run(d):
    old,new,pos=load_inputs(d)
    model=freeze(old)
    a,b=[score(x,pos,model) for x in (old,new)]
    for col in ('primary','creation','defense'):
        mask=(a[col]!=EMPTY)&(b[col]!=EMPTY)&(new['min']>old['min'])
        print(col,b[col].value_counts().to_dict(),'retained',int((mask&(a[col]==b[col])).sum()),int(mask.sum()))
    for k in ('scoring_guard','connector','facilitating_big','frequent_screens'):
        print(k,b[k].value_counts(dropna=False).to_dict())
    print('alternate',int((b.alternate!='').sum()))
    for mask in [new['min']>=0,new['min']>=150]:
        print('coverage',int(mask.sum()),*[int((mask&(b[c]!=EMPTY)).sum()) for c in ('primary','defense')],
              int((mask&(b.primary!=EMPTY)&(b.defense!=EMPTY)).sum()))
    compare(old,new)
    check(old,new,fit(old))
    tag_check(old,new)
    return b


if __name__=='__main__':
    d=Path(sys.argv[1])
    run(d).to_json(d/'roles03.private.json',orient='index')
    from role_export import export
    export(d)
