"""Translate frozen research output into website IDs without changing assignments."""
import json
from pathlib import Path

LABELS = json.loads(Path(__file__).with_name('role_labels.json').read_text())
OFFENSE = {
    'Spot-up spacer': 'spot_up', 'Ball-screen organizer': 'pnr_handler',
    'Catch-and-drive attacker': 'driver', 'Offensive rebounder': 'offensive_rebounder',
    'Roll screener': 'roller', 'Movement shooter': 'movement_shooter',
    'Isolation creator': 'iso', 'Pop screener': 'popper',
    'Cutter': 'cutter', 'Post option': 'post',
    'Unclassified': None, '': None
}
CREATION = {'Primary creator': 'primary', 'Secondary creator': 'secondary',
            'Off ball': 'off_ball', 'Unclassified': None}


def matchups(value):
    ids = [] if value in ('', 'Unclassified') else value.split(' / ')
    if any(i not in LABELS['matchup'] for i in ids):
        raise ValueError(value)
    return ids


def translate(row):
    return dict(primary=OFFENSE[row['primary']], secondary=OFFENSE[row['secondary']],
                creation=CREATION[row['creation']], defense=matchups(row['defense']),
                alternate=matchups(row['alternate']),
                tags={k: row[k] for k in LABELS['tags']})


def export(directory):
    rows = json.loads((directory/'roles03.private.json').read_text())
    data = dict(version=1, labels=LABELS, players={k: translate(v) for k,v in rows.items()})
    (directory/'roles_web.private.json').write_text(json.dumps(data, allow_nan=False))
    return data


if __name__ == '__main__':
    import sys
    export(Path(sys.argv[1]))
