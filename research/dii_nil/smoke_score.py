"""Research-only NIL scoring smoke test; public DI data + invented examples only.

No private DII inputs, no trained DII coefficients, no production writes.
The existing DI model is used in its authorized repository.
"""
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NIL = ROOT / "scripts/nil_model"
sys.path.insert(0, str(NIL))
import joblib
from nil_season_engine import score_model
from features import feat
from season_features import enrich

MAJORS = {"ACC", "Big Ten", "Big 12", "Big East", "SEC"}
def read(path):
    return json.loads(path.read_text())

def verified_score(asset, row, prior, context):
    features = enrich(feat(row, prior, context), row, prior, int(row["season"]), context)
    missing = set(asset["features"]) - set(features)
    if missing:
        raise ValueError("Feature contract mismatch: " + str(sorted(missing)))
    amount = score_model(asset, row, prior, int(row["season"]), context)
    if not 20000 <= amount <= 20000000:
        raise ValueError("Unexpected native model dollar range")
    return amount

def clamp_price(x):
    return int(round(max(20000, min(20000000, x))))

def metrics(pairs, factor=1.0):
    predictions = [clamp_price(raw * factor) for raw, actual in pairs]
    actuals = [actual for raw, actual in pairs]
    return {
        "n": len(pairs),
        "mae_dollars": round(statistics.mean(abs(x-y) for x,y in zip(predictions, actuals)), 2),
        "median_absolute_log_error": round(statistics.median(abs(math.log(x/y)) for x,y in zip(predictions, actuals)), 6),
        "median_ratio": round(statistics.median(x/y for x,y in zip(predictions, actuals)), 6),
    }

def example(minutes, fga40, share3, p2, p3, fta40, ft, reb40, ast40, stl40, blk40, tov40, pf40, position, start_rate):
    # Deliberately fictional translated DI profiles. No real player identity.
    gp = 30
    total = gp * minutes
    scale = total / 40
    fga = fga40 * scale
    a3 = fga * share3
    a2 = fga - a3
    m2, m3 = a2*p2, a3*p3
    fta = fta40 * scale
    ftm = fta*ft
    pts = 2*m2 + 3*m3 + ftm
    reb, ast = reb40*scale, ast40*scale
    return dict(season=2027,gp=gp,gs=gp*start_rate,minutes=total,mpg=minutes,
        position=position,pts=pts,ppg=pts/gp,reb=reb,rpg=reb/gp,ast=ast,apg=ast/gp,
        stl=stl40*scale,blk=blk40*scale,tov=tov40*scale,pf=pf40*scale,
        oreb=reb*.3,dreb=reb*.7,fga=fga,fgm=m2+m3,two_pa=a2,two_pm=m2,
        three_pa=a3,three_pm=m3,fta=fta,ftm=ftm,two_pt_pct=p2,three_pt_pct=p3,
        ft_pct=ft,efg_pct=(m2+1.5*m3)/fga,ts_pct=pts/(2*(fga+.44*fta)))

def main():
    asset = joblib.load(NIL / "nil_estimation_model_core_shadow.joblib")
    assert asset.get("type") == "catboost"
    facts = read(ROOT / "public/portal_factual_data.json")["players"]
    anchors = read(ROOT / "public/stock_watch/v4_preseason_2027_candidate.json")
    assert anchors["season"] == 2027 and len(anchors["byESPNId"]) == 3052
    assert anchors["baselineVersion"] == "V4_FROZEN_SITE_V771_3052_2026_10_27"
    teams = read(NIL / "source_data/torvik_team_context.json")["teams"]["2026"]["teams"]
    fit, test, big12 = [], [], []
    for pid, price in anchors["byESPNId"].items():
        entry = facts.get(pid, {})
        rows = [r for r in entry.get("seasons", []) if int(r.get("season") or 0) == 2026 and float(r.get("gp") or 0) > 0]
        if len(rows) != 1 or not isinstance(price, (int,float)) or not 20000 <= price <= 20000000:
            continue
        row = rows[0]
        ctx = teams.get(str(row.get("teamId") or ""))
        if not ctx or ctx.get("conference") not in MAJORS or not 1 <= float(ctx["rank"]) <= float(ctx["rankTotal"]) or float(row.get("minutes") or 0) <= 0:
            continue
        raw = verified_score(asset, row, [], ctx)
        is_test = int(hashlib.sha256(pid.encode()).hexdigest()[:8],16)%5 == 0
        (test if is_test else fit).append((raw,price))
        if is_test and ctx["conference"] == "Big 12":
            big12.append((raw,price))
    assert len(fit)>=100 and len(test)>=30 and len(big12)>=10, "Insufficient public benchmark sample"
    factor = math.exp(statistics.median(math.log(price/raw) for raw,price in fit))
    # Only aggregate diagnostics are printed. This split evaluates calibration,
    # not whether the original CatBoost training was independent of these V4 prices.
    ctx = {"rank":53,"rankTotal":365,"conference":"Big 12"}
    cases = {
        "fictional_depth_guard": example(8,10,.45,.45,.32,2.5,.72,4,3,1,.15,2.5,3.5,"G",0),
        "fictional_rotation_guard": example(18,13,.45,.51,.36,3.5,.76,4.8,4,1.4,.2,2.1,3,"G",.1),
        "fictional_rotation_big": example(18,10,.08,.58,.30,4,.70,11,1.7,.9,2,2.4,3.8,"C",.1),
    }
    output = {}
    for label,row in cases.items():
        raw = verified_score(asset,row,[],ctx)
        assert verified_score(asset,row,[],ctx)==raw
        output[label] = {"assumed_mpg":row["mpg"],"assumed_ppg":round(row["ppg"],2),
            "raw_dollars":raw,"illustrative_aligned_dollars":clamp_price(raw*factor)}
    print(json.dumps({
        "status":"RESEARCH_ONLY_NOT_APPROVED",
        "calibration_scope":"Public DI high-major benchmark only; historical DII IDs not excluded in this smoke test",
        "fit_n":len(fit),"factor":factor,"holdout_raw":metrics(test),
        "holdout_aligned":metrics(test,factor),"big12_holdout_raw":metrics(big12),
        "big12_holdout_aligned":metrics(big12,factor),
        "fictional_examples_only":output,
        "assumed_destination_rank":53,"assumed_games":30,
        "private_dii_data_used":False,"production_publication":False
    },indent=2,allow_nan=False))

if __name__ == "__main__":
    main()
