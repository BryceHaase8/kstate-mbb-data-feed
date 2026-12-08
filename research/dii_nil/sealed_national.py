"""One-time national DII scoring, with no private plaintext in GitHub logs.
Use existing authorized model, not the production publisher.
"""
import json,struct,hashlib,math,sys,zlib
from sealed_pilot import receiver,kdf,seal_output,make_row,un64,b64,ROOT,NIL,LABEL,FIELDS
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
P=ROOT/'research/dii_nil/national_sealed_input.json'
FMT=struct.Struct('<IB16f')
OUTFMT=struct.Struct('<III')
POS=['Unknown','G','F','C','G/F','F/G','F/C','C/F']
T='mpg fga40 fta40 three_share two_pct three_pct ft_pct reb40 ast40 stl40 blk40 tov40 oreb_share pf40 start_rate'.split()
CAPS=[(0,40),(0,30),(0,20),(0,1),(.15,.85),(.10,.65),(.25,.99),(0,25),(0,15),(0,8),(0,10),(0,12),(0,1),(0,10),(0,1)]
def main():
    assert P.stat().st_size<2000000
    e=json.loads(P.read_text());assert set(e)=={'sender','nonce','ciphertext'}
    shared=receiver().exchange(X25519PublicKey.from_public_bytes(un64(e['sender'])))
    raw=AESGCM(kdf(shared,b'input')).decrypt(un64(e['nonce']),un64(e['ciphertext']),LABEL+b'/input')
    d=zlib.decompressobj();data=d.decompress(raw,2000000);assert d.eof and not d.unused_data and not d.unconsumed_tail
    p=json.loads(data);assert set(p)=={'schema','count','packed','reply','digest'} and p['schema']==3 and 1<=p['count']<=5000
    binary=un64(p['packed']);assert len(binary)==p['count']*FMT.size and hashlib.sha256(binary).hexdigest()==p['digest']
    sys.path.insert(0,str(NIL))
    import joblib
    from nil_season_engine import score_model
    from features import feat
    from season_features import enrich
    asset=joblib.load(NIL/'nil_estimation_model_core_shadow.joblib');assert asset.get('type')=='catboost'
    ctx={'rank':53,'rankTotal':365,'conference':'Big 12'};season=2028;games=30
    def score(z,pos,mpg):
        q=dict(z);q['mpg']=mpg
        q['twoa40']=q['fga40']*(1-q['three_share']);q['threea40']=q['fga40']*q['three_share']
        q['twom40']=q['twoa40']*q['two_pct'];q['threem40']=q['threea40']*q['three_pct'];q['ftm40']=q['fta40']*q['ft_pct']
        q['pts40']=2*q['twom40']+3*q['threem40']+q['ftm40'];q['oreb40']=q['reb40']*q['oreb_share'];q['dreb40']=q['reb40']-q['oreb40']
        row=make_row([q[k] for k in FIELDS],games,season,pos)
        assert set(asset['features'])<=set(enrich(feat(row,[],ctx),row,[],season,ctx))
        v=score_model(asset,row,[],season,ctx);assert 20000<=v<=20000000
        return v
    seen=set();out=bytearray()
    for i,pos,*rates in FMT.iter_unpack(binary):
        assert i not in seen and 0<=pos<len(POS) and i<10000;seen.add(i)
        v=rates[:15];r=rates[15]
        assert all(math.isfinite(x) and lo-1e-6<=x<=hi+1e-6 for x,(lo,hi) in zip(v,CAPS)) and 0<r<=40 and 0<v[0]<=40
        v=[max(lo,min(hi,x)) for x,(lo,hi) in zip(v,CAPS)]
        z=dict(zip(T,v));base=score(z,POS[pos],v[0]);risk=score(z,POS[pos],r)
        out.extend(OUTFMT.pack(i,base,risk))
    e=seal_output({'schema':3,'digest':p['digest'],'packed':b64(out),'model_sha256':hashlib.sha256((NIL/'model.joblib.aesgcm').read_bytes()).hexdigest()},p['reply'])
    s=json.dumps(e,separators=(',',':'))
    for j in range(0,len(s),8000):print(f'DII_NATIONAL_RESULT_{j//8000:03d}='+s[j:j+8000])
    print('National scoring completed; encrypted output only; no production publishing.')
if __name__=='__main__':
    try:main()
    except Exception:
        print('National scoring failed closed. No input diagnostics emitted.')
        sys.exit(1)
