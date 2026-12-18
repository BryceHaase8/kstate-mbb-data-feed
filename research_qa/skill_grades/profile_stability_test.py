from profile_stability import choose,validate
from profile_support import shot_traits

def test():
    pos='Guard'
    first,a=choose(pos,{'Combo Guard':1.2},120,None)
    b={'Scoring Guard':1.1}
    held,c=choose(pos,b,135,a)
    assert held==first and c['pending']==[pos,'Scoring Guard']
    assert choose(pos,b,135,c)==(held,c)
    assert choose(pos,b,148,c)[0]==(pos,'Scoring Guard')
    assert choose(pos,{'Combo Guard':1},156,c)[1]['pending'] is None
    assert choose(pos,{'Playmaking Guard':1.8},140,a)[0][1]=='Playmaking Guard'
    assert choose('Wing',{'Slashing Wing':2},145,a)[0]==first
    assert choose(pos,b,81,dict(a,minutes=78))[0][1]=='Scoring Guard'
    _,pending=choose(pos,{},130,a)
    assert choose(pos,{},146,pending)[0][1] is None
    for day in ['2026-12-16','2026-12-17']:
        try:validate(dict(season=2027,version=42,through=day,state={}), '2026-12-16')
        except ValueError:pass
        else:raise AssertionError('invalid state date accepted')
    def labels(**r):
        t=[]
        shot_traits(r,t)
        return [x for _,x in t]
    z=dict(three=35,located3=30,corner=18,located=60,fga=70)
    assert 'Corner Shooter' in labels(**z)
    assert not labels(**dict(z,located=35))
    assert not labels(**dict(z,located3=40))
    assert not labels(fga=50,deep=3,deepMade=3,tight3=20,tightMade=14)
    assert 'Lob Threat' in labels(fga=50,lobs=5)
    assert 'Floater Game' in labels(fga=50,floaters=10)
    print('PASS confirmation, reversal, inactivity, position boundary, expiry, state dates, shot coverage')
if __name__=='__main__':test()
