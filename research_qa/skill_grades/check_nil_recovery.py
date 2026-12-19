"""Inject failures against two private daily bundles. No publication."""
from unittest.mock import patch
import nil_daily_shadow as daily
from nil_daily_shadow import Path,sys,restore,build,digest,check,tempfile

def tree(root):
    return {str(f.relative_to(root)):digest(f) for f in root.rglob('*') if f.is_file()}

def run(d,previous,current):
    before=tree(previous)
    # Reuse the already balanced proposal to isolate the writer from model fitting.
    x=restore(current)
    x['select']=x.candidate
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/'next'
        for p,frame,error in [(current,x,'Stale or repeated'),(previous,x.iloc[:100],'Incomplete panel')]:
            try:build(d,frame,p,dest)
            except ValueError as exc:check(error in str(exc),'Unexpected failure')
            else:raise RuntimeError('Bad input accepted')
            check(not dest.exists(),'Partial release')
        original=daily.record
        def interrupt(*args,**kwargs):
            original(*args,**kwargs)
            raise InterruptedError('simulated failure after history write')
        with patch.object(daily,'record',interrupt):
            try:build(d,x,previous,dest)
            except InterruptedError:pass
            else:raise RuntimeError('Interrupt missing')
        check(not dest.exists() and tree(previous)==before,'Rollback failed')
        build(d,x,previous,dest)
        check(tree(dest)==tree(current),'Retry output differs')
        try:build(d,x,previous,dest)
        except ValueError as exc:check('already exists' in str(exc),'Unexpected error')
        else:raise RuntimeError('Duplicate write')
        check(tree(dest)==tree(current) and tree(previous)==before,'Prior release changed')
        print('PASS stale, partial, interrupted, retry and duplicate checks')

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
