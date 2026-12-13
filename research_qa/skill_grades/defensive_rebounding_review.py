"""Private later-game checks on individual collection and team recovery."""
import numpy as np
import defensive_rebounding_v01 as d
from offensive_rebounding_review import recovery
from offensive_rebounding_v01 import FREEZE,window,totals,centered


def review(data,m,day,roles):
    result = recovery(data,m,day)
    result['dreb'] = result.pop('wins')
    a = window(data,FREEZE,day)
    defenders = a[:,2:7]
    # Each recorded rebound is credited to at most one of the five defenders.
    y = (defenders==a[:,[-1]]).astype(float)
    assert np.array_equal(y.sum(1),a[:,-2])
    t = totals(data,FREEZE)
    mu,k,pace = (m['base'][j] for j in ('mu','strength','pace'))
    n = np.maximum(t['boards'],pace*t['minutes'])
    estimates = dict(opportunity=mu+centered(t,m['base']),
                     minutes=(t['boards']+mu*k)/(n+k),
                     raw=np.divide(t['wins'],t['chances'],out=np.full(len(roles),mu),where=t['chances']>0))
    # Determine typical rates for the five estimated role slots from earlier outcomes only.
    byrole = np.bincount(roles,weights=t['wins'],minlength=6)
    totals_byrole = np.bincount(roles,weights=t['chances'],minlength=6)
    typical = (byrole+k*mu)/(totals_byrole+k)
    typical[0] = mu
    estimates['role'] = typical[roles]
    errors = {key:((prob[defenders]-y)**2).mean(1) for key,prob in estimates.items()}
    games,ix = np.unique(a[:,1],return_inverse=True)
    draws = np.random.default_rng(20).integers(len(games),size=(2000,len(games)))
    def compare(other):
        diff = np.bincount(ix,weights=errors['opportunity']-errors[other])
        return np.quantile(diff[draws].sum(1)/np.bincount(ix)[draws].sum(1),[.025,.975]).tolist()
    result['collection'] = {key:float(loss.mean()) for key,loss in errors.items()}
    result['collectionVsMinutes'] = compare('minutes')
    result['collectionVsRole'] = compare('role')
    grades = np.array([r['grade'] for r in d.score(data,m,FREEZE)])
    result['roleSplits'] = {}
    for slot in range(1,6):
        mask = roles[defenders]==slot
        def band(condition):
            selected = mask & condition[defenders]
            return [int(selected.sum()),float(y[selected].mean()) if selected.any() else None]
        result['roleSplits'][slot] = [band(grades<45),band(grades>=65)]
    return result
