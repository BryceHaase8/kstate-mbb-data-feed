"""Use verified downstream replay with corrected candidate.
If the corrected possession payload differs, also replay the original V3
candidate for a direct incremental comparison. Private inputs stay scratch.
"""
import argparse,copy,shutil,json
from pathlib import Path
import downstream_shadow as ds
def main(a):
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    root=a.out;root.mkdir(exist_ok=False)
    original=a.uncorrected_possession
    corrected=a.candidate_possession
    report=ds.read(a.possession_report)
    assert report["legacyReconciliation"]["baselineOverCapPlayersAfter"]==0
    differs=ds.read(original)!=ds.read(corrected)
    assert differs==(report["legacyReconciliation"]["correctedV3VsOriginalV3"]["changed"]>0)
    opts=copy.copy(a);del opts.uncorrected_possession
    opts.out=root/"corrected"
    if differs:
        other=copy.copy(opts);other.out=root/"uncorrected"
        other.profile=root/"original-profile-model"
        shutil.copytree(opts.profile,other.profile)
        other.candidate_possession=original
    ds.run(opts)
    result=ds.read(opts.out/"summary.json")
    result["legacyCorrectionDownstream"]={"candidatePossessionChanged":differs}
    if differs:
        ds.run(other)
        p,q=other.out/"candidate",opts.out/"candidate"
        result["legacyCorrectionDownstream"].update(
            profiles=ds.profile_compare(ds.read(p/"profiles.json"),ds.read(q/"profiles.json")),
            fit=ds.fit_compare(ds.read(p/"system-fit.json"),ds.read(q/"system-fit.json")),
            rosterValue=ds.value_compare(ds.read(p/"value-2028.json"),ds.read(q/"value-2028.json")))
    else:
        result["legacyCorrectionDownstream"]["identicalDownstreamInputs"]=True
    ds.write(root/"summary.json",result)
    print("PBP_V3_RECONCILED_DOWNSTREAM="+json.dumps(result,sort_keys=True),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","syn","profile","fit-research","scripts","out","control-grades","control-possession","candidate-grades","candidate-possession","uncorrected-possession","grade-report","possession-report"):
        p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
