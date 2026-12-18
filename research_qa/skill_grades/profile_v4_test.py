from profile_v4 import profile
g=[1,'',1,'G',"6' 2"]
f=[2,'',1,'F',"6' 8"]
def test():
    handler=dict(min=220,handler=80,ast=38,handlerPass=48,pnrThree=3)
    assert 'P&R Distributor' in profile(g,handler)['traits']
    assert 'P&R Threes' not in profile(g,handler)['traits']
    assert 'P&R Threes' in profile(g,dict(handler,pnrThree=20))['traits']
    assert not profile(g,dict(handler,min=20))['traits']
    assert not profile(g,dict(min=200,handler=50))['traits']
    stretch=profile(f,dict(min=260,spot=28,three=48,fga=90))
    assert stretch['position']=='Forward' and stretch['archetype']=='Stretch Four'
    assert profile(f,dict(min=220,cut=30))['archetype']=='Slashing Forward'
    assert profile(f,dict(min=220,spot=15,oreb=32))['archetype']=='Rebounding Forward'
    assert profile(g,dict(min=220,spot=40,three=38,fga=55,stationary3=25))['archetype']=='Spot-Up Shooter'
    from collections import Counter
    h=Counter(minutes=600,three_pa=120,fga=180)
    assert profile(g,dict(min=0),h)['archetype']=='Shooting Guard'
    assert not profile(g,dict(min=0),Counter(minutes=200,three_pa=70))['archetype']
    shooter=dict(min=220,spot=40,three=55,fga=80,movement3=40,offScreen=30)
    assert profile(g,shooter)['archetype']=='Movement Shooter'
    creator=dict(shooter,handler=90,handlerPass=50,ast=37,rejectL=20)
    assert profile(g,creator)['archetype']=='Playmaking Guard'
    assert 'Rejects Screens' in profile(g,creator)['traits']
    assert profile(f,dict(min=200,handler=24,ast=22,handlerPass=12))['archetype']=='Point Forward'
    assert profile(f,dict(min=200,post=14,ast=21,postPass=10))['archetype']=='Passing Forward'
    assert 'Drives Left' in profile(g,dict(min=200,drive=40,left=32))['traits']
    assert 'Rim Protector' in profile(f,dict(min=200,screen=13,blk=12),None,{'rim':93})['traits']
    print('PASS')
if __name__=='__main__':test()

def check_snapshot(d,day):
    import json
    from profile_v4 import evaluate
    grades,battle=(json.loads((d/name).read_text()) for name in ('grades.json','possession.json'))
    for g,b in [(dict(grades,through='2000-01-01'),battle),(grades,dict(battle,through='2000-01-01')),
                (grades,dict(battle,possessionBattle={}))]:
        try:
            evaluate(d,day,g,b)
        except ValueError as e:
            assert 'Unmatched' in str(e)
        else:
            raise AssertionError('accepted mismatched snapshot')
    print('PASS date and identity guards')
