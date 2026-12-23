"""Offline comparison of archived offensive reports against subsequent rotations."""
from impact_defense import experiment, regular, shrink, residual_usage, load, rates
from impact_player import panel, verified, design, Path, np, pd, sys, Ridge
import json


def features(rows, ids, minutes, position):
    assert not rows.duplicated(['id','role']).any() and (rows.n >= 0).all()
    volume, quality = {}, {}
    for role, x in rows.groupby('role'):
        x = x.set_index('id')
        assert x.value.notna().any()
        volume[role] = x.n / (minutes.reindex(x.index) + 100)
        quality[role] = shrink(x.n, x.value, x.team)
        if role == 'drive':
            passes = pd.DataFrame({k: shrink(x.n, x[k]/100, x.team) for k in ['two','three']})
    v = pd.DataFrame(volume).reindex(ids).fillna(0)
    blocks = dict(creation=v[['drive','pick','iso']], movement=v[['cut','screen']],
                  spacing=v[['open','spot']], passing=passes.reindex(ids).fillna(0),
                  efficiency=pd.DataFrame(quality).reindex(ids).fillna(0))
    blocks['full'] = pd.concat(list(blocks.values()), axis=1)
    blocks['adjusted'] = residual_usage(blocks['creation'], minutes, position)
    blocks['role'] = pd.concat([residual_usage(v, minutes, position),
                                blocks['passing'], blocks['efficiency']], axis=1)
    return blocks


def adjust(a,b,y,w,z,base):
    residual = y - a@base[0] + b@base[1]
    model = Ridge(alpha=20000*z.shape[1], fit_intercept=False)
    model.fit(a@z, residual, sample_weight=w)
    return .25 * (z@model.coef_)


def offense(root, hist):
    defense = experiment(root,hist)
    def add(day,box,train,ids,f,scores):
        defense(day,box,train,ids,f,scores)
        rows = pd.DataFrame(json.loads((root/f'off{day:02}.json').read_text()),
                            columns=['id','team','role','n','value','two','three'])
        info = json.loads((root/f'f{day:02}.json').read_text())['players']
        current = {i:v['latest'] for i,v in info.items() if v['latest']['season']==2027}
        teams = {i:str(v['teamId']) for i,v in current.items()}
        pos = pd.Series({i:current.get(i,{}).get('position') for i in ids})
        rows = rows[rows.id.isin(ids)&(rows.team==rows.id.map(teams))]
        print('offense coverage',rows.loc[rows.n>0,'id'].nunique(),len(ids))
        blocks = features(rows,ids,box.groupby('id').minutes.sum(),pos)
        inputs = design(train,ids)
        for name,frame in blocks.items():
            base = scores['split']
            delta = adjust(*inputs,regular(frame),base)
            scores[name] = base + np.stack([delta,np.zeros_like(delta)])
            if name == 'creation':
                scores['combined'] = scores['split_usage'] + np.stack([delta,np.zeros_like(delta)])
            if name == 'full':
                scores['tilt'] = base + np.stack([delta,-delta])
                for key in ['split_usage','independent']:
                    other = scores[key]
                    d = adjust(*inputs,regular(frame),other)
                    scores[key+'_off'] = other + np.stack([d,np.zeros_like(d)])
    return add


def freeze(root, hist, data):
    # Dec 22 ESPN inputs and Dec 21 reports, before any subsequent games.
    import hashlib
    def capture(day,box,train,ids,f,scores):
        assert day == 22 and train.date.max() <= '2026-12-22'
        offense(root,hist)(21,box,train,ids,f,scores)
        keys = ['site','split','creation','split_usage','combined']
        payload = dict(cutoff='2026-12-22',ids=list(ids),
                       models={k:scores[k].tolist() for k in keys})
        raw = json.dumps(payload,allow_nan=False,separators=(',',':')).encode()
        target = root/'frozen-impact-22.json'
        if target.exists():
            assert target.read_bytes()==raw
        else:
            with target.open('xb') as stream:
                target.chmod(0o600)
                stream.write(raw)
        print('frozen',len(ids),hashlib.sha256(raw).hexdigest())
    panel(root,22,data,capture)


def run(root,archive):
    past = load(archive)
    prior = past[past.season==2026]
    assert prior.date.max()<'2026-10-01'
    hist = rates(prior)
    hist['minutes'] = np.log1p(prior.groupby('id').minutes.sum())
    data = verified(root)
    freeze(root,hist,data)
    outputs = [panel(root,day,data,offense(root,hist)) for day in [7,13]]
    frames = [v[0] for v in outputs]
    t = pd.concat(frames)
    assert t.index.is_unique
    ix = np.random.default_rng(42).integers(len(t),size=(3000,len(t)))
    for key in 'site split creation adjusted combined movement spacing passing efficiency full role tilt split_usage split_usage_off independent independent_off'.split():
        diff = t[key+'_net']-t.split_net
        boot = 100*diff.values[ix].sum(1)/t.null.values[ix].sum(1)
        print(key,*np.round([*[100*x[key+'_net'].sum()/x.null.sum() for x in frames+[t]],
              100*t[key+'_o'].sum()/t.null.sum(),100*t[key+'_chance'].sum()/t.chance_null.sum(),
              *np.quantile(boot,[.025,.975])],4))
    p = outputs[-1][1]
    p = p[(p.oexp>=10)&(p.dexp>=10)&p.total.notna()]
    for group in [p.minutes>=200,hist.minutes.reindex(p.index).fillna(0)>=np.log1p(300),p.position]:
        for label,g in p.groupby(group):
            if len(g)>=100:
                print(label,len(g),*[round(g[k+'o'].corr(g.oobs),4) for k in ['site','split','creation']],
                      *[round(g[k+'d'].corr(g.dobs),4) for k in ['split','split_usage']])


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
