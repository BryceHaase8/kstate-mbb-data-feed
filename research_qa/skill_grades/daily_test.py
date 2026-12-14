"""Check refresh boundaries on archived inputs. No website or remote writes."""
from daily_publish import assemble,select,verify,read,ROSTER
import json,sys
from pathlib import Path

d=Path(sys.argv[1]).resolve()
repo=Path('../..').resolve()
rev,day=select(repo,d/'syn','18f2a5a','e006e23')
assert day=='2026-12-12'
verify(d/'live/new',day)
try:
    verify(d/'newer','2026-12-13')
except ValueError:pass
else:raise AssertionError('Accepted late lineup archive')
roster=read(repo,'6a37b6f',ROSTER)
prior=json.loads((d/'remote.json').read_text())
fresh=assemble(d/'live/refresh',roster,day,prior)
assert fresh==json.loads((d/'feed/grades.json').read_text())
for invalid in [dict(prior,through='2026-12-13'),dict(prior,count=7000)]:
    try:assemble(d/'live/refresh',roster,day,invalid)
    except ValueError:pass
    else:raise AssertionError('Rollback or roster loss')
print('PASS complete archive, late advanced feed, live roster, published bytes decoded, rollback and roster loss')
