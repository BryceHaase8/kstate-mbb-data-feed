"""Run from a disposable checkout of the numeric inputs. No public writes."""

import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def read(path):
    return json.loads(Path(path).read_text())


def strength(s, t):
    x = s["teams"][t]
    return [x["adjO"] - s["avg"], s["avg"] - x["adjD"]]


def raw(s, i, t, u):
    q = s["people"][i + ":" + t]
    return [
        *strength(s, t),
        *strength(s, u),
        float(t != u),
        q["mpg"],
        q["min"],
        q["o"],
        q["d"],
        q["soloO"],
        q["soloD"],
        q["stl"],
        q["blk"],
        q["dr"],
        q["pf"],
    ]


def extra(x, q):
    gp, start, m, ast, to, tsa, three, ft, oreb, dr, blk, pts = q
    mpg = x[5]
    r = 40 / (m + 120)
    low = max(0, 1 - mpg / 18)
    return [
        start / gp,
        *[r * k for k in [ast, to, tsa, three, ft, oreb, dr, blk, pts - 1.05 * tsa]],
        low,
        low * r * blk,
        low * r * dr,
        low * x[10],
        r * (ast + tsa) * mpg / 30,
        mpg * x[7] / 30,
        mpg * x[8] / 30,
    ]


def vector(s, key, dest):
    return raw(s, *key.split(":"), dest) + extra(
        raw(s, *key.split(":"), dest), s["people"][key]["extra"]
    )


def model():
    return make_pipeline(StandardScaler(), Ridge(30))


def build():
    boxes = read("boxes.json")
    s, b = boxes["prior"], boxes["live"]
    impact = read("impact.json")
    assert impact["model"] == "current-v4-rc2" and impact["through"] == b["through"]
    assert (
        impact["season"] == 2027
        and impact["schema"] == 1
        and impact["count"] == len(impact["players"])
    )
    assert len(b["teams"]) == 365 and len(b["people"]) >= 3500
    idx = {}
    for k in s["people"]:
        i = k.split(":")[0]
        idx[i] = k if i not in idx else None
    X = []
    Y = []
    groups = []
    for key, v in impact["players"].items():
        i, t = key.split(":")
        assert len(v) == 9 and np.isfinite(v).all()
        if idx.get(i) and t in s["teams"]:
            X.append(vector(s, idx[i], t))
            Y.append(v[:2])
            groups.append(t)
    assert len(X) > 2000
    X, Y, groups = map(np.array, (X, Y, groups))
    eligible = groups != "2306"
    fit = model().fit(X[eligible], Y[eligible])
    keys = sorted(b["people"])

    def values(home):
        return fit.predict(
            [vector(b, k, k.split(":")[1] if home else "2306") for k in keys]
        )

    players = values(False)
    staying = values(True)
    team_ids = sorted(b["teams"])
    totals = []
    for t in team_ids:
        mask = [j for j, k in enumerate(keys) if k.endswith(":" + t)]
        w = [b["people"][keys[j]]["min"] for j in mask]
        totals.append(5 * np.average(staying[mask], weights=w, axis=0))
    z = np.array(totals)
    target = np.array([strength(b, t) for t in team_ids])
    # One positive scale keeps player ordering independent of lineup composition.
    scale = np.std(target.sum(1)) / np.std(z.sum(1))
    assert 0.25 < scale < 4
    offset = target.mean(0) - scale * z.mean(0)
    teams = z * scale + offset
    methods = read("public/stock_watch/freshman_preseason_2027_candidate.json")[
        "methodByESPNId"
    ]
    fresh = [
        v[:2]
        for k, v in impact["players"].items()
        if methods.get(k.split(":")[0]) == "UNRANKED_SCHOOL_PRIOR_2026"
    ]
    assert len(fresh) > 300
    ranked = [
        v[:2]
        for k, v in impact["players"].items()
        if methods.get(k.split(":")[0]) == "RANKED_HS_2026_27"
    ]
    assert len(ranked) > 200
    data = dict(
        schema=1,
        season=2028,
        through=b["through"],
        model="roster-v2-rc1",
        avg=b["avg"],
        teams=dict(zip(team_ids, teams.tolist())),
        players=dict(zip(keys, players.tolist())),
        ranked=np.mean(ranked, axis=0).tolist(),
        offset=offset.tolist(),
        scale=float(scale),
        unranked=np.mean(fresh, axis=0).tolist(),
    )
    print(
        "training, players, teams, scale, correlation",
        len(X),
        len(keys),
        len(teams),
        round(scale, 3),
        round(np.corrcoef(z.sum(1), target.sum(1))[0, 1], 3),
    )
    Path("candidate.json").write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":"), sort_keys=True)
    )


if __name__ == "__main__":
    build()
