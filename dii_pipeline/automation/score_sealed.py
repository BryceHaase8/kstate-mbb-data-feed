#!/usr/bin/env python3
"""Open the DII seed only in the existing protected GitHub scoring runtime.
No plaintext seed file, raw role prices, secret values or decrypted model artifacts.
"""
import argparse,base64,gzip,hashlib,json,os,sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey,X25519PublicKey
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from daily_nil import load_seed,enrich
SALT=bytes.fromhex('5db4b25263c016e5e7d506753553b3f4ba4cc0aeed52ae66a44d8d29b71190dd')
PILOT=b'dii-research-pilot-2026-12-08-v1'
LABEL=b'dii-consolidated-v8-seed-2026-12-10'
RECIPIENT=base64.b64decode('vYtx3TWoDpL1wac/OSWlOsup5acN4B2dW0IEKAPWQz8=')
ENVELOPE_SHA='0ef014ad2311708c1610ca2f980b7645ecb1b719fadc9b59c055e90390b65d09'
def kdf(key,info):
    return HKDF(algorithm=hashes.SHA256(),length=32,salt=SALT,info=info).derive(key)
class SeedText:
    def __init__(self,packed):self.packed=packed
    def read_text(self):return base64.b64encode(self.packed).decode('ascii')
def open_seed(path):
    # Consume the existing secret only within this process; no child processes.
    key=base64.b64decode(os.environ.pop('NIL_MODEL_KEY'),validate=True)
    if len(key)!=32:raise ValueError('invalid model authorization')
    private=X25519PrivateKey.from_private_bytes(kdf(key,PILOT+b'/receiver-seed'))
    if private.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)!=RECIPIENT:raise ValueError('recipient mismatch')
    raw=base64.b64decode(path.read_text().strip(),validate=True)
    if len(raw)>400000 or hashlib.sha256(raw).hexdigest()!=ENVELOPE_SHA:raise ValueError('encrypted seed checksum')
    d=json.loads(raw)
    if set(d)!={'schema','sender','nonce','ciphertext'} or d['schema']!=1:raise ValueError('encrypted seed schema')
    shared=private.exchange(X25519PublicKey.from_public_bytes(base64.b64decode(d['sender'],validate=True)))
    packed=AESGCM(kdf(shared,LABEL+b'/key')).decrypt(base64.b64decode(d['nonce'],validate=True),base64.b64decode(d['ciphertext'],validate=True),LABEL)
    # Original scorer verifies the exact decompressed seed SHA and anchor count.
    return load_seed(SeedText(packed))
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--seed',type=Path,required=True);p.add_argument('--feed',type=Path,required=True);p.add_argument('--previous-feed',type=Path);p.add_argument('--source-commit',required=True);a=p.parse_args()
    model,anchors=open_seed(a.seed)
    enrich(a.source,model,anchors,a.feed,a.previous_feed,a.source_commit)
if __name__=='__main__':
    try:main()
    except Exception:
        print('Protected DII score failed closed; no private diagnostics or partial output.')
        sys.exit(1)
