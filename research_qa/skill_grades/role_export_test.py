import sys
from role_export import *

d = Path(sys.argv[1])
raw = json.loads((d/'roles03.private.json').read_text())
web = export(d)['players']
assert web.keys() == raw.keys()
for mapping, group in [(OFFENSE,'offense'),(CREATION,'creation')]:
    ids = [i for i in mapping.values() if i]
    assert len(ids)==len(set(ids)) and set(ids)==set(LABELS[group])
for key, row in web.items():
    source = raw[key]
    for k in ('primary','secondary','creation'):
        mapping = CREATION if k=='creation' else OFFENSE
        assert row[k] == mapping[source[k]]
    for k in ('defense','alternate'):
        assert ' / '.join(row[k]) == source[k].replace('Unclassified','')
    assert all(source[k] is v for k,v in row['tags'].items())
print(len(web), 'records verified')
