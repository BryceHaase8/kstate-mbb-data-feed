"""Skill 20. Defensive share of player-credited rebound decisions."""
from pathlib import Path
import json
import numpy as np
import rim_defense_data as source
import offensive_rebounding_v01 as shared


def load(root):
    # First five are defenders. The outcome is one for a defensive win.
    return shared.reconcile(source.load(root,boards='defensive'))


def fit(data):
    return dict(shared.fit(data),skill='dreb')


def score(data,m,day):
    if m.get('skill')!='dreb':
        raise ValueError('Use the defensive fit')
    return shared.score(data,m,day)


def staff_grades(rows):
    return shared.staff_grades(rows)


def roles(root,data,cut):
    """Heuristic role minutes in verified pre-cutoff games. Audit only."""
    a = data[3]
    index = {key:i for i,key in enumerate(data[0])}
    minutes = np.zeros((len(index),5))
    for gid in np.unique(a[a[:,0]<=cut,1]):
        path = Path(root)/'data/advanced_2027_verified_games'/f'{gid}.json'
        for pid,r in json.loads(path.read_text())['lineup'].items():
            i = index.get(pid+':'+str(r['teamId']))
            if i is not None:
                minutes[i] += r['positions']
    largest = minutes.argmax(axis=1)
    return np.where(minutes.sum(axis=1)>0,largest+1,0)
