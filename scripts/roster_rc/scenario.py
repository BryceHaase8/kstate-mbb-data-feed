"""Offline scenario reader. Positive defense means fewer points allowed."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent


@lru_cache
def calibration():
    games = np.genfromtxt(ROOT / "games.csv", delimiter=",", skip_header=1)
    game = LogisticRegression(fit_intercept=False).fit(
        games[:, :2], games[:, 2], sample_weight=games[:, 3]
    )
    history = np.genfromtxt(ROOT / "history.csv", delimiter=",", skip_header=1)
    bid = LogisticRegression().fit(history[:, [3, 1]], history[:, 4])
    return game, bid, json.loads((ROOT / "slates.json").read_text())


def estimate(d, net, schedule=None):
    game, bid, profiles = calibration()
    refs = {i: sum(v) for i, v in d["teams"].items() if i != "2306"}
    pool = sorted(refs.values())
    bubble = pool[-51]
    if schedule is not None:
        if schedule["season"] != 2028 or not 25 <= len(schedule["games"]) <= 40:
            raise ValueError("schedule season or length")
        slates = [[(refs[t], site) for t, site in schedule["games"]]]
    else:
        slates = [
            [(np.quantile(pool, q), site) for q, site in slate] for slate in profiles
        ]
    prob = []
    wins = []
    wab = []
    for slate in slates:
        opp, site = np.array(slate).T
        if not np.isin(site, [-1, 0, 1]).all():
            raise ValueError("bad site")

        def expected(x):
            return expit(np.c_[x - opp, site] @ game.coef_[0]).sum()

        w = expected(net)
        value = w - expected(bubble)
        wins.append(w)
        wab.append(value)
        prob.append(bid.predict_proba([[value, 1]])[0, 1])
    return dict(
        odds=float(np.mean(prob)),
        wins=float(wins[0]) if schedule else None,
        wab=float(wab[0]) if schedule else None,
        mode="supplied" if schedule else "historical schedule proxy",
    )


def run(d, through, rows, new=None, schedule=None, with_bid=True):
    if (
        d["through"] != through
        or d["season"] != 2028
        or d["schema"] != 1
        or d["model"] != "roster-v2-rc1"
    ):
        raise ValueError("candidate date or version mismatch")
    if len(d["teams"]) != 365 or len(d["players"]) < 3500 or not 0 < d["scale"] < 4:
        raise ValueError("coverage or scale")
    seen = set()
    total = 0.0
    missing = 0.0
    z = np.array(d["offset"], float)
    new = new or {}
    for k, m in sorted(rows):
        i = k.split(":")[0]
        if i in seen or not i or type(m) not in (int, float) or not 0 <= m <= 40:
            raise ValueError("bad rotation")
        seen.add(i)
        total += m
        if m == 0:
            continue
        if k in d["players"]:
            v = d["players"][k]
        elif k in new and k.startswith("new-"):
            missing += m
            kind = new[k]
            if type(kind) is int:
                if not 1 <= kind <= 500:
                    raise ValueError("rank out of range")
                n, o, de, _ = next(
                    row
                    for row in np.loadtxt(
                        ROOT / "cohorts.csv", delimiter=",", skiprows=1
                    )
                    if row[3] >= kind
                )
                v = [o / n, de / n]
            elif kind == "ranked":
                v = d["ranked"]
            elif kind == "unranked":
                v = d["unranked"]
            elif kind in ("dii", "juco", "international", "unknown"):
                v = [0, 0]
            else:
                raise ValueError("unrecognized entrant")
        else:
            raise ValueError("unmatched ID")
        if np.shape(v) != (2,) or not np.isfinite(v).all():
            raise ValueError("bad rating")
        z += d["scale"] * np.array(v) * m / 40
    if abs(total - 200) > 1e-7 or missing > 40:
        raise ValueError("minutes or coverage")
    other = np.array([x for k, x in d["teams"].items() if k != "2306"])
    if (
        not np.isfinite(d["avg"])
        or other.shape != (364, 2)
        or not np.isfinite(other).all()
        or not np.isfinite(z).all()
    ):
        raise ValueError("corrupt")
    ranks = 1 + (np.c_[other, other.sum(1)] > np.r_[z, z.sum()]).sum(0)
    res = dict(
        off=d["avg"] + z[0],
        defense=d["avg"] - z[1],
        margin=z.sum(),
        ranks=ranks.tolist(),
        priorMinutes=missing,
    )
    if with_bid:
        res.update(estimate(d, z.sum(), schedule))
    return res
