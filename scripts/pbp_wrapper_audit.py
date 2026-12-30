#!/usr/bin/env python3
"""Actual production wrapper rehearsal on a NEW game day.
Everything takes place in isolated runner git clones, never pushes.
"""
import argparse,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
import pbp_main_publish as publisher
import pbp_recovery_stage as stage
import pbp_release_guard as guard
import pbp_daily_integration as daily
import pbp_downstream_integration as downstream
from pbp_source_select import profile_pins

HERE=Path(__file__).resolve().parent
DAY="2026-12-29"
OLD_ESPN="4c24858ad3a647a01e5a5498f59d5dfd2762b31b"
OLD_GRADE_SYN="d74ce4b9e0ddf3f279ceaf277e5fb45b8d89fa59"
OLD_FEED="d4cd53a0feaf138e182c1cb8d0ee06e28bc86cf1"
def git(root,*args,env=None):return guard.git(root,*args,env=env)
def call(cwd,*args,env=None):subprocess.run(list(map(str,args)),cwd=cwd,env=env,check=True)
def archive(repo,rev,root,*paths):downstream.archive(repo,rev,root,*paths)
def read(p):return stage.read(Path(p))
def local_overlay(repo,base,root):
    # Actual main path payload, including evidence. No ref is ever pushed.
    files=[]
    for rel in [*publisher.PUBLIC,publisher.SIDE]:
        files.extend((f,str(f.relative_to(root))) for f in (root/rel).glob("*") if f.is_file())
    for rel in (publisher.META,publisher.INDEX):
        files.append((root/rel,str(rel)))
    for f in (root/"data/advanced_2027_verified_games").glob("*.json"):
        files.append((f,str(f.relative_to(root))))
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=tmp+"/idx",GIT_AUTHOR_NAME="Local validation",GIT_AUTHOR_EMAIL="test@invalid",GIT_COMMITTER_NAME="Local validation",GIT_COMMITTER_EMAIL="test@invalid")
        git(repo,"read-tree",base,env=env)
        for f,path in sorted(files,key=lambda x:x[1]):
            oid=git(repo,"hash-object","-w",str(f.resolve()),env=env)
            git(repo,"update-index","--add","--cacheinfo","100644,"+oid+","+path,env=env)
        tree=git(repo,"write-tree",env=env)
        return git(repo,"commit-tree",tree,"-p",base,"-m","Local recovery publisher output",env=env)
def run(a):
    for k in ("repo","syn","feed_repo","defense","battle","history","profile","fit","fit_research","strategy","out"):
        setattr(a,k,getattr(a,k).resolve())
    a.out.mkdir(parents=True,exist_ok=False)
    # Verify the precise provenance lookup that the real profile publisher
    # will perform before spending time on national grade calculations.
    git(a.feed_repo,"reset","--hard",a.feed)
    previous_profile=git(a.feed_repo,"log","-1","--format=%H","--","profiles.json")
    assert previous_profile=="1eeeada89671c82440e16488b5650a082b65458a","Wrong prior Profiles history"
    ep,sp,rp=profile_pins(a.feed_repo,previous_profile)
    assert (ep,sp,rp)==("2419a33ae1259308db0bc70171a3fd7d8b584bea",OLD_GRADE_SYN,a.roster)
    fitpin=git(a.syn,"rev-list","-1","--before="+DAY+"T23:59:59Z",a.synpin)
    assert fitpin==OLD_GRADE_SYN,"Wrong Fit history"
    print("WRAPPER_PREFLIGHT="+json.dumps(dict(profileCommit=previous_profile,fitPin=fitpin)),flush=True)
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",OPPORTUNITY_MODE="publish")
    result={"through":DAY,"productionWrites":False}
    def save():
        guard.write(a.out/"summary.json",result)
        print("WRAPPER_PROGRESS="+json.dumps(result,sort_keys=True),flush=True)
    with tempfile.TemporaryDirectory(prefix="pbp-wrappers-") as tmp:
        w=Path(tmp)
        root=w/"current";old=w/"prior"
        paths=["public/portal_game_logs_2027",*map(str,publisher.PUBLIC),"data/advanced_2027_pbp","data/advanced_2027_verified_games","data/advanced_2027_player_box.csv.gz","data/roster_2027_advanced.json"]
        archive(a.repo,a.main,root,*paths)
        archive(a.repo,OLD_ESPN,old,*paths)
        roster=w/"roster.json";roster.write_bytes(subprocess.check_output(["git","-C",str(a.repo),"show",a.roster+":research_data/staged/roster_2027_fast_ready.json"]))
        first=publisher.run(old,roster)
        assert first["through"]=="2026-12-28"
        assert first["added"]=={"shots":35,"onoff":60,"positions":211}
        prior_index=read(old/publisher.INDEX)
        # Start from actual new-day strict archives, plus old published
        # recovered views. Check retention across a real change of game day.
        for rel in [*publisher.PUBLIC,publisher.SIDE]:
            if (root/rel).exists():shutil.rmtree(root/rel)
            shutil.copytree(old/rel,root/rel)
        for rel in (publisher.META,publisher.INDEX):shutil.copyfile(old/rel,root/rel)
        try:
            current=publisher.run(root,roster)
            guard.hold_if_regressed(prior_index,read(root/publisher.INDEX))
            result["incremental"]={"status":"passed","from":first["through"],"to":current["through"]}
        except ValueError as exc:
            # Preserve the hold in results, then separately test bootstrap
            # on fresh strict data. A hold is NOT certified retention.
            result["incremental"]={"status":"hold","reason":str(exc)}
            shutil.rmtree(root)
            archive(a.repo,a.main,root,*paths)
            current=publisher.run(root,roster)
        assert current["through"]==DAY
        result["publisher"]=current;save()
        recovered=local_overlay(a.repo,a.main,root)
        # Both the pinned strict entry point and the actual production
        # wrapper run from the same old published grades, on the new day.
        control=w/"control";candidate=w/"candidate"
        for d in (control,candidate):
            d.mkdir()
            for f in ("grades.json","possession.json","profiles.json"):
                (d/f).write_bytes(subprocess.check_output(["git","-C",str(a.repo),"show",a.feed+":"+f]))
        for d,rev in ((control,a.main),(candidate,recovered)):
            call(HERE,sys.executable,HERE/"pbp_model_daily.py","grades",a.defense,a.repo,a.syn,rev,a.synpin,a.roster,d/"grades.json",env=env)
        cg,ng=read(control/"grades.json"),read(candidate/"grades.json")
        assert cg["through"]==ng["through"]==DAY
        result["grades"]={"count":ng["count"],"changed":sum(cg["grades"][k]!=ng["grades"][k] for k in cg["grades"]),"comparison":daily.compare(cg,ng,"grades")};save()
        prior=w/"prior-fit";call(a.battle,sys.executable,"possession_history.py",a.history,prior,env=env)
        for d,rev in ((control,a.main),(candidate,recovered)):
            call(HERE,sys.executable,HERE/"pbp_model_daily.py","possession",a.battle,a.repo,a.syn,rev,a.synpin,a.roster,prior,d/"result","--bootstrap",env=env)
            shutil.copyfile(d/"result/possession.json",d/"possession.json")
        cp,np=read(control/"possession.json"),read(candidate/"possession.json")
        assert cp["through"]==np["through"]==DAY
        result["possession"]=daily.compare(cp,np,"possessionBattle");save()
        # Real profile_publish uses previous committed public profile
        # metadata + current grades in the working tree; the isolated clone
        # points HEAD at the candidate or strict main commit, respectively.
        for d,rev in ((control,a.main),(candidate,recovered)):
            git(a.repo,"update-ref","refs/heads/pbp-local-model",rev)
            git(a.repo,"symbolic-ref","HEAD","refs/heads/pbp-local-model")
            git(a.feed_repo,"reset","--hard",a.feed)
            for f in ("grades.json","possession.json"):
                shutil.copyfile(d/f,a.feed_repo/f)
            dest=d/"profile-output";dest.mkdir()
            call(HERE,sys.executable,HERE/"pbp_profile_recovery.py",a.profile,a.repo,a.syn,a.feed_repo,a.roster,dest,env=env)
            shutil.copyfile(dest/"profiles.json",d/"profiles.json")
            assert read(d/"profiles.json")["through"]==DAY
        result["profiles"]=downstream.profile_compare(read(control/"profiles.json"),read(candidate/"profiles.json"));save()
        # Production Fit and Roster Value consume unchanged public contracts.
        fitroot=w/"fit-inputs";archive(a.repo,a.main,fitroot,"data/roster_2027_advanced.json","public/portal_game_logs_2027","public/portal_factual_data.json")
        assert fitpin==git(a.syn,"rev-list","-1","--before="+DAY+"T23:59:59Z",a.synpin),"Fit history changed during run"
        fit_env=dict(env,RESEARCH=str(a.fit_research))
        for d in (control,candidate):
            call(a.fit,"bash","run.sh",d,fitroot,a.syn,fitpin,d/"system-fit.json",env=fit_env)
            call(a.fit,"node","verify.cjs",d,env=fit_env)
        result["fit"]=downstream.fit_compare(read(control/"system-fit.json"),read(candidate/"system-fit.json"));save()
        vsrc=w/"value-inputs"
        archive(a.repo,a.feed,vsrc,"stock-v6.json","roster-2028.json","impact.json")
        archive(a.repo,a.main,vsrc,"data/roster_2027_advanced.json","public/portal_game_logs_2027")
        for d in (control,candidate):
            for f in ("profiles.json","system-fit.json"):shutil.copyfile(d/f,vsrc/f)
            pins=d/"source-pins.json";dest=d/"value-2028.json"
            call(a.strategy,"node","input_guard.cjs","prepare",vsrc,pins,env=env)
            call(a.strategy,"node","build.cjs",vsrc,dest,env=env)
            call(a.strategy,"node","verify.cjs",dest,env=env)
            call(a.strategy,"node","input_guard.cjs","publish",vsrc,pins,dest,env=env)
        result["value"]=downstream.value_compare(read(control/"value-2028.json"),read(candidate/"value-2028.json"))
        # Validate all five new-day numerical outputs together as a
        # backfill rehearsal, retaining the existing website file names.
        bundle=w/"bundle";bundle.mkdir()
        for f in guard.MODELS:
            target=bundle/f;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(candidate/Path(f).name,target)
        result["modelCount"]=guard.validate_models(bundle,DAY)
        result["complete"]=True;save()
        print("PBP_NEW_DAY_WRAPPERS="+json.dumps(result,sort_keys=True),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","syn","feed-repo","defense","battle","history","profile","fit","fit-research","strategy","out"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("main","feed","synpin","roster"):p.add_argument("--"+k,required=True)
    run(p.parse_args())
