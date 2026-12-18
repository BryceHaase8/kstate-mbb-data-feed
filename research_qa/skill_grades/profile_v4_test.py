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
    print('PASS')
if __name__=='__main__':test()
