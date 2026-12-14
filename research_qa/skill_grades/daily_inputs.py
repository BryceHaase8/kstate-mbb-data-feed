"""Build a local Git tree with the portal roster. Never push this object."""
from pathlib import Path
import json,os,subprocess,sys,tempfile

def overlay(repo,rev,roster):
    with tempfile.TemporaryDirectory() as d:
        def git(*args):
            return subprocess.check_output(['git','-C',str(repo),*args],env=dict(os.environ,GIT_INDEX_FILE=d+'/idx')).decode().strip()
        git('read-tree',rev)
        oid=git('hash-object','-w',str(Path(roster).resolve()))
        git('update-index','--add','--cacheinfo','100644,'+oid+',data/roster_2027_advanced.json')
        return git('write-tree')

if __name__=='__main__':
    print(overlay(*sys.argv[1:]))
