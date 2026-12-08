"""One-time encrypted DII scoring pilot. No private plaintext is logged or committed.
The transport key is domain-separated from the existing model key; no secret is moved.
Only JSON data (never executable code) is accepted.
"""
import base64, hashlib, json, math, os, pathlib, sys, zlib
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
ROOT=pathlib.Path(__file__).resolve().parents[2]
NIL=ROOT/'scripts/nil_model'
PAYLOAD=ROOT/'research/dii_nil/pilot_sealed.json'
SALT=bytes.fromhex('5db4b25263c016e5e7d506753553b3f4ba4cc0aeed52ae66a44d8d29b71190dd')
LABEL=b'dii-research-pilot-2026-12-08-v1'
def kdf(key,info):return HKDF(algorithm=hashes.SHA256(),length=32,salt=SALT,info=LABEL+b'/'+info).derive(key)
def b64(b):return base64.b64encode(b).decode()
def un64(s):return base64.b64decode(s,validate=True)
def pub(k):return k.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
def receiver():
    key=un64(os.environ.pop('NIL_MODEL_KEY'))
    if len(key)!=32:raise ValueError('invalid model authorization')
    return X25519PrivateKey.from_private_bytes(kdf(key,b'receiver-seed'))
def open_envelope(k,e):
    if set(e)!={'sender','nonce','ciphertext'}:raise ValueError('bad envelope')
    shared=k.exchange(X25519PublicKey.from_public_bytes(un64(e['sender'])))
    raw=AESGCM(kdf(shared,b'input')).decrypt(un64(e['nonce']),un64(e['ciphertext']),LABEL+b'/input')
    d=zlib.decompressobj(); data=d.decompress(raw,200000)
    if not d.eof or d.unused_data or d.unconsumed_tail:raise ValueError('bad compression')
    return json.loads(data)
def seal_output(data,target):
    k=X25519PrivateKey.generate(); shared=k.exchange(X25519PublicKey.from_public_bytes(un64(target)))
    nonce=os.urandom(12);raw=zlib.compress(json.dumps(data,separators=(',',':'),allow_nan=False).encode(),9)
    return {'sender':b64(pub(k)),'nonce':b64(nonce),'ciphertext':b64(AESGCM(kdf(shared,b'output')).encrypt(nonce,raw,LABEL+b'/output'))}
FIELDS='mpg start_rate fga40 fta40 twoa40 threea40 twom40 threem40 ftm40 pts40 reb40 oreb40 dreb40 ast40 stl40 blk40 tov40 pf40'.split()
def make_row(vals,games,season,pos):
    if len(vals)!=len(FIELDS) or not all(type(x) in (float,int) and math.isfinite(x) and 0<=x<=100 for x in vals):raise ValueError('bad rates')
    p=dict(zip(FIELDS,vals))
    if not 1<=games<=40 or not 0<p['mpg']<=40 or not 0<=p['start_rate']<=1 or pos not in {'G','F','C','G/F','F/G','F/C','C/F','Unknown'}:raise ValueError('bad scenario')
    f=p['mpg']*games/40
    row={'season':season,'position':pos,'gp':games,'minutes':p['mpg']*games,'mpg':p['mpg'],'gs':p['start_rate']*games}
    for dest,src in {'two_pm':'twom40','two_pa':'twoa40','three_pm':'threem40','three_pa':'threea40','ftm':'ftm40','fta':'fta40',**{k:k+'40' for k in ['pts','reb','oreb','dreb','ast','stl','blk','tov','pf']}}.items():row[dest]=p[src]*f
    row['fgm']=row['two_pm']+row['three_pm'];row['fga']=row['two_pa']+row['three_pa']
    if abs(row['pts']-2*row['two_pm']-3*row['three_pm']-row['ftm'])>0.0001 or abs(row['reb']-row['oreb']-row['dreb'])>0.0001:raise ValueError('inconsistent totals')
    if any(row[m]>row[a]+1e-8 for m,a in [('two_pm','two_pa'),('three_pm','three_pa'),('ftm','fta')]):raise ValueError('invalid makes')
    def div(n,d):return n/d if d>0 else None
    row.update(ppg=row['pts']/games,rpg=row['reb']/games,apg=row['ast']/games,two_pt_pct=div(row['two_pm'],row['two_pa']),three_pt_pct=div(row['three_pm'],row['three_pa']),ft_pct=div(row['ftm'],row['fta']),efg_pct=div(row['fgm']+.5*row['three_pm'],row['fga']),ts_pct=div(row['pts'],2*(row['fga']+.44*row['fta'])))
    return row
def main():
    k=receiver()
    if not PAYLOAD.exists():
        print('DII_PILOT_PUBLIC_KEY='+b64(pub(k)));return
    if PAYLOAD.stat().st_size>150000:raise ValueError('oversize envelope')
    p=open_envelope(k,json.loads(PAYLOAD.read_text()))
    if p['schema']!=1 or not 1<=len(p['rows'])<=60:raise ValueError('invalid pilot')
    sys.path.insert(0,str(NIL))
    import joblib
    from nil_season_engine import score_model
    from features import feat
    from season_features import enrich
    asset=joblib.load(NIL/'nil_estimation_model_core_shadow.joblib')
    assert asset.get('type')=='catboost'
    def score(row,team):
        if set(asset['features'])-set(enrich(feat(row,[],team),row,[],int(row['season']),team)):raise ValueError('feature mismatch')
        x=score_model(asset,row,[],int(row['season']),team)
        if not 20000<=x<=20000000:raise ValueError('bad price')
        return x
    facts=json.loads((ROOT/'public/portal_factual_data.json').read_text())['players']
    teams=json.loads((NIL/'source_data/torvik_team_context.json').read_text())['teams']['2026']['teams']
    v4=json.loads((ROOT/'public/stock_watch/v4_preseason_2027_candidate.json').read_text())['byESPNId']
    records=[];seen=set()
    for token,mode,pid,pos,vals,gp,dest,actual_minutes in p['rows']:
        if token in seen or mode not in ('v1','risk','oof') or not str(pid).isdigit():raise ValueError('bad identity')
        seen.add(token)
        if mode=='oof':
            a=[r for r in facts.get(str(pid),{}).get('seasons',[]) if int(r.get('season') or 0)==2026 and float(r.get('gp') or 0)>0]
            if len(a)!=1 or str(a[0].get('teamId'))!=str(dest) or int(a[0]['gp'])!=gp or abs(float(a[0]['minutes'])-actual_minutes)>1 or str(dest) not in teams:
                records.append([token,mode,'source_mismatch',None,None,None]);continue
            ctx=teams[str(dest)]
            row=make_row(vals,gp,2026,pos)
            records.append([token,mode,'ok',score(row,ctx),score(a[0],ctx),v4.get(str(pid))])
        else:
            row=make_row(vals,gp,2027,pos)
            ctx={'rank':53,'rankTotal':365,'conference':'Big 12'}
            records.append([token,mode,'ok',score(row,ctx),None,None])
    print('DII_PILOT_SEALED_RESULT='+json.dumps(seal_output({'schema':1,'records':records},p['reply']),separators=(',',':')))
    print('Private historical pilot complete. Only encrypted result emitted; no data or model published.')
if __name__=='__main__':
    try:main()
    except Exception:
        # Exceptions may contain private fields. Do not print them.
        print('Pilot failed closed. No private diagnostics or model data emitted.')
        sys.exit(1)
