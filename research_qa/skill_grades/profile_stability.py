"""One private record per athlete/team. Advance only on new playing evidence."""
from datetime import date

def choose(pos,labels,m,previous):
    best=max(labels,key=labels.get,default=None)
    selected=(pos,best)
    if previous and previous['role'] and previous['minutes']>=80 and m>=previous['minutes']:
        old=(previous['position'],previous['role'])
        if m==previous['minutes']:
            return old,previous.copy()
        lead=labels.get(best,0)
        clear=pos==old[0] and lead>=1.4 and lead>=1.25*labels.get(old[1],1)
        repeat=previous['pending']==[pos,best]
        if old!=selected and not (clear or repeat):
            selected=old
    pending=[pos,best] if selected!=(pos,best) else None
    return selected,dict(position=selected[0],role=selected[1],minutes=m,pending=pending)

def validate(batch,day):
    if batch is None:return {}
    if batch['season']!=2027 or batch['version']!=42 or date.fromisoformat(batch['through'])>=date.fromisoformat(day):
        raise ValueError('Expected earlier V4.2 state in this season')
    return batch['state']
