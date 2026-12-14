"""Rebuild role IDs from matched snapshots. Only display assignments leave scratch."""
import json, subprocess, sys, tempfile
from pathlib import Path
from daily_publish import select, git, read, ROSTER
from archetype_v03 import load_inputs, freeze, score
from role_export import export


def run(repo, syn, espn, synergy, rosterpin, output):
    sp = git(syn,'rev-parse',synergy)
    rev, day = select(repo,syn,espn,sp)
    roster = read(repo,rosterpin,ROSTER)
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        file = d/'roster.json'
        file.write_text(json.dumps(roster))
        subprocess.run(['node','archetype_inputs.cjs',repo,syn,d,file,rev,sp],check=True)
        old,new,pos = load_inputs(d)
        result = score(new,pos,freeze(old))
        result.to_json(d/'roles03.private.json',orient='index')
        players = export(d)['players']
        assert set(players)==set(pos.index)
        for field in ['primary','defense']:
            assert sum(bool(p[field]) for p in players.values()) >= 3000
        batch = dict(version=1,season=2027,through=day,count=len(players),players=players)
        print(day,len(players))
        Path(output).write_text(json.dumps(batch,separators=(',',':')))


if __name__=='__main__':
    run(*sys.argv[1:])
