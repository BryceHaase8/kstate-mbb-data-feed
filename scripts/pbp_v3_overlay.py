"""Opt-in V3 overlays; preserve V2 default and immutable pinned models."""
from pbp_daily_integration import replace
def prepare(work,mode):
    if mode=="grades":
        replace(work/"daily_defense.py","def score(old,new,day):\n    result={}","def score(old,new,day):\n    from pbp_v3.daily import grade_score\n    return grade_score(old,new,day,Path(__file__).parent)\n\ndef v2_score(old,new,day):\n    result={}")
        replace(work/"opportunity_events.py","def counts(root,after=0):\n    result={}","def counts(root,after=0):\n    from pathlib import Path\n    from pbp_v3.daily import opportunity_counts\n    return opportunity_counts(root,after,Path(__file__).parent)\n\ndef v2_counts(root,after=0):\n    result={}")
    elif mode=="possession":
        replace(work/"possession_daily.py","        b=Model(keys,logs,games,history,board_data,prior,ctx)","        if not reference:\n            from pbp_v3.daily import possession_prior\n            os.environ['PBP_RECOVERY_NEW_ROOT']=str(root.resolve())\n            board_data=possession_prior(root,keys,logs,games,board_data,Path(__file__).parent)\n        b=Model(keys,logs,games,history,board_data,prior,ctx)")
    else:raise ValueError("Unknown V3 model")
