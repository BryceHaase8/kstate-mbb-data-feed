"""Private comparison only. No mutation of published grades."""
import json,sys
from pathlib import Path
import numpy as np
from opportunity_replay import arrays,SKILLS,read

SHORTLIST={'shooting','creation','screening','post','disruption'}

def preview(run,feed):
    keys,old,all20,_,a=arrays(run,feed,run/'new/data/current_player_season_stats.csv')
    use=np.array([s in SHORTLIST for s in SKILLS])
    new=np.where(use,all20,old)
    assert len(keys)==feed['count'] and set(feed['grades'])==set(keys)
    assert np.array_equal(new[:,~use],old[:,~use])
    assert np.all(new[:,0]<=old[:,0])
    assert np.array_equal(old[a[:,1,1]==0,1:],new[a[:,1,1]==0,1:])
    for j in np.where(use)[0]:
        delta=new[:,j]-old[:,j]
        print(SKILLS[j],int((delta!=0).sum()),int((delta<=-5).sum()),int((delta>=5).sum()),int(delta.min()),int(delta.max()))
    print('Total profiles',len(keys),'changed',np.any(new!=old,axis=1).sum())
    def payload(matrix):
        return dict(feed,grades={key:dict(zip(SKILLS,row.tolist())) for key,row in zip(keys,matrix)})
    return payload(new),payload(all20)

if __name__=='__main__':
    run=Path(sys.argv[1])
    preview(run,read(Path(sys.argv[2])))
