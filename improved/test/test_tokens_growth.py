"""Tests on made-up files. MADE UP, FOR EXECUTION ONLY.   python3 -m pytest -q test"""
import csv
import datetime as dt
import itertools
import os
import sys

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "code")]
import tokens_growth as g
from make_test_files import make

COLS = ["org_id", "adoption_date", "period_start", "chatgpt_output_tokens", "codex_output_tokens"]


def frame(rows, extra=()):
    d = pd.DataFrame(rows, columns=COLS + list(extra))
    for c in ("adoption_date", "period_start"):
        d[c] = pd.to_datetime(d[c])
    return d.rename(columns={"chatgpt_output_tokens": "chatgpt", "codex_output_tokens": "codex"})


def total(t, month, cohort=None, col="total"):
    x = t[t.month == pd.Period(month, "M")]
    if cohort:
        x = x[x.cohort == pd.Period(cohort, "Q")]
    return x[col].sum()


def second_calculation(path, month_rule, adoption_week, last_week, ended, sample):
    """The same quantities day by day with plain Python, written apart from the code under test."""
    with open(path) as f:
        rows = [r for r in csv.DictReader(x for x in f if not x.startswith("#"))]
    day = dt.date.fromisoformat
    first = {}
    for r in rows:
        first[r["org_id"]] = min(first.get(r["org_id"], dt.date.max), day(r["adoption_date"]))
    stop = dt.date(2026, 3, 31)
    rows = [r for r in rows if dt.date(2024, 1, 1) <= first[r["org_id"]] <= stop and r["workspace_active"] == "1"
            and day(r["period_start"]) <= stop and (sample == "all" or r["in_analysis_sample"] == "1")]
    if ended == "drop":
        newest = max(day(r["period_start"]) for r in rows)
        alive = {r["org_id"] for r in rows if (newest - day(r["period_start"])).days < 7}
        rows = [r for r in rows if r["org_id"] in alive]
    tot = {}
    for r in rows:
        a, w = first[r["org_id"]], day(r["period_start"])
        week = [w + dt.timedelta(days=i) for i in range(7)]
        if week[-1] < a or (adoption_week == "skip" and w < a):
            continue
        tokens = float(r["chatgpt_output_tokens"] or 0) + float(r["codex_output_tokens"] or 0)
        if month_rule == "start":
            use = week[:1]
        elif month_rule == "middle":
            use = week[3:4]
        else:
            use = [x for x in week if x >= a and (last_week == "full" or x <= stop)]
        for x in use:
            key = ((x.year, x.month), a <= dt.date(2025, 6, 30))
            tot[key] = tot.get(key, 0) + tokens / len(use)
    t0, t1 = [sum(v for k, v in tot.items() if k[0] == m) for m in ((2025, 6), (2026, 3))]
    c0, c1 = [tot.get((m, True), 0) for m in ((2025, 6), (2026, 3))]
    return t1 / t0, c1 / c0, 100 * (c1 - c0) / (t1 - t0)


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    p = tmp_path_factory.mktemp("made_up") / "panel.csv"
    with open(p, "w") as f:
        f.write("# MADE UP, FOR EXECUTION ONLY\n")
        make(3).to_csv(f, index=False)
    return str(p)


@pytest.mark.parametrize("rules", list(itertools.product(["prorate", "start", "middle"], ["count", "skip"],
                                                         ["cut", "full"], ["keep", "drop"], ["all", "flag"])))
def test_equals_second_calculation(panel, rules, tmp_path):
    keys = ("month_rule", "adoption_week", "last_week", "ended", "sample")
    num = g.run(g.read_panel(panel), **dict(zip(keys, rules)))[1]
    assert np.allclose(list(num.values()), second_calculation(panel, *rules), rtol=1e-9)
    # the same with weeks that begin on the weekday of each organization's adoption
    d = pd.read_csv(panel, comment="#")
    shift = pd.to_timedelta(pd.to_datetime(d.adoption_date).dt.weekday, unit="D")
    d["period_start"] = (pd.to_datetime(d.period_start) + shift).dt.strftime("%Y-%m-%d")
    own = str(tmp_path / "own_weeks.csv")
    d.to_csv(own, index=False)
    num = g.run(g.read_panel(own), **dict(zip(keys, rules)))[1]
    assert np.allclose(list(num.values()), second_calculation(own, *rules), rtol=1e-9)


def test_ended_with_weeks_on_each_firms_own_day():
    """Two firms active to the end, weeks from Monday and from Thursday, and one that ended: only the last is dropped."""
    rows = [(o, a, w, 70, 0) for o, a, b in (("mon", "2025-06-02", "2026-03-31"), ("thu", "2025-06-05", "2026-03-31"),
                                             ("gone", "2025-06-03", "2026-03-20")) for w in pd.date_range(a, b, freq="7D")]
    log = g.run(frame(rows), ended="drop")[2]
    assert log.organizations.iloc[0] == 3 and log.organizations.iloc[-1] == 2


def test_planted_growth_from_daily_records():
    """Old firm: constant 10 a day in June 2025, 40 a day in March 2026. New firm: 30 a day from November 2025."""
    rows = [("old", "2024-05-01", d, 10 if d < pd.Timestamp("2026-01-01") else 40, 0)
            for d in pd.date_range("2025-06-01", "2026-03-31")]
    rows += [("new", "2025-11-10", d, 20, 10) for d in pd.date_range("2025-11-10", "2026-03-31")]
    t, num, _ = g.run(frame(rows), unit="day")
    june, march = 30 * 10, 31 * 40
    assert num["fixed_cohort_multiple"] == pytest.approx(march / june)
    assert num["total_multiple"] == pytest.approx((march + 31 * 30) / june)
    assert num["fixed_cohort_share_pct"] == pytest.approx(100 * (march - june) / (march + 31 * 30 - june))
    assert total(t, "2026-03", "2025Q4", "index_codex") == pytest.approx(31 * 10 / june)
    assert total(t, "2025-06", col="index_total") == pytest.approx(1)


BASE = [("z", "2024-02-01", "2025-06-09", 100, 0), ("z", "2024-02-01", "2026-03-09", 100, 0)]


def test_week_across_two_months_is_split_by_days():
    t, _, _ = g.run(frame(BASE + [("a", "2024-05-01", "2025-06-30", 70, 0)]))
    assert total(t, "2025-06", "2024Q2") == pytest.approx(10)
    assert total(t, "2025-07", "2024Q2") == pytest.approx(60)


def test_adoption_inside_a_week():
    row = [("a", "2025-07-03", "2025-06-30", 40, 0)]
    t, _, log = g.run(frame(BASE + row))
    assert total(t, "2025-06", "2025Q3") == 0 and total(t, "2025-07", "2025Q3") == pytest.approx(40)
    t, _, _ = g.run(frame(BASE + row), adoption_week="skip")
    assert total(t, "2025-07") == 0
    t, _, _ = g.run(frame(BASE + [("a", "2025-07-07", "2025-06-30", 40, 0)]))   # the week ended the day before
    assert total(t, "2025-06") + total(t, "2025-07") == pytest.approx(100)


def test_edges_of_the_rules():
    t, _, _ = g.run(frame(BASE + [("a", "2025-07-06", "2025-06-30", 40, 0)]))    # adopted on the last day of the week
    assert total(t, "2025-07", "2025Q3") == pytest.approx(40)
    t, _, _ = g.run(frame(BASE + [("a", "2025-07-07", "2025-07-07", 40, 0)]), adoption_week="skip")   # on the first day
    assert total(t, "2025-07", "2025Q3") == pytest.approx(40)
    t, _, _ = g.run(frame(BASE + [("a", "2024-05-01", "2025-06-27", 40, 0)]), month_rule="middle")   # middle day: June 30
    assert total(t, "2025-06", "2024Q2") == pytest.approx(40)
    # week of June 30 counted whole in June, firm adopted on July 2: in the June total, not among the earlier adopters
    num = g.run(frame(BASE + [("a", "2025-07-02", "2025-06-30", 100, 0)]), month_rule="start")[1]
    assert num["total_multiple"] == pytest.approx(0.5) and num["fixed_cohort_multiple"] == pytest.approx(1)


def test_last_week_of_the_panel():
    row = [("a", "2024-05-01", "2026-03-30", 70, 0)]
    assert total(g.run(frame(BASE + row))[0], "2026-03", "2024Q2") == pytest.approx(70)
    assert total(g.run(frame(BASE + row), last_week="full")[0], "2026-03", "2024Q2") == pytest.approx(20)


def test_adoption_window_and_first_adoption():
    rows = BASE + [("early", "2023-12-31", "2025-06-09", 5, 0), ("first", "2024-01-01", "2025-06-09", 7, 0),
                   ("last", "2026-03-31", "2026-03-30", 9, 0), ("late", "2026-04-01", "2026-03-30", 11, 0),
                   ("two", "2025-08-01", "2026-02-02", 1, 0), ("two", "2025-02-01", "2026-02-09", 1, 0)]
    t, _, log = g.run(frame(rows))
    assert total(t, "2025-06") == pytest.approx(107)
    assert total(t, "2026-03") == pytest.approx(109)
    assert total(t, "2026-02", "2025Q1") == pytest.approx(2)
    assert log.organizations.iloc[0] == 6 and log.organizations.iloc[1] == 4


def test_blank_tokens_are_zero_and_header_line_is_skipped(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("# MADE UP\n" + ",".join(COLS) + "\n007,2024-02-01,2025-06-09,,4\n007,2024-02-01,2026-03-09,8,\n")
    d = g.read_panel(str(p))
    assert d.org_id.tolist() == ["007", "007"]
    assert g.run(d)[1]["total_multiple"] == pytest.approx(2)


@pytest.mark.parametrize("bad", ["no_column", "negative", "twice", "no_date", "flag"])
def test_bad_files_are_refused(tmp_path, bad):
    d = make(2, orgs=5)
    if bad == "no_column":
        d = d.drop(columns="adoption_date")
    if bad == "negative":
        d.loc[3, "chatgpt_output_tokens"] = -1
    if bad == "twice":
        d = pd.concat([d, d.tail(1)])
    if bad == "no_date":
        d.loc[3, "adoption_date"] = None
    if bad == "flag":
        d.loc[3, "workspace_active"] = 2
    p = tmp_path / "bad.csv"
    d.to_csv(p, index=False)
    with pytest.raises(ValueError):
        g.read_panel(str(p))


def test_verdict_band():
    for v, word in ((6.73, "yes"), (7.27, "yes"), (6.71, "no"), (7.29, "no")):
        assert g.compare({"total_multiple": v})[1].endswith(word)


def test_command_line_and_figures(panel, tmp_path):
    import figures
    g.main([panel, str(tmp_path)])
    figures.main(str(tmp_path / "monthly.csv"), str(tmp_path))
    for f in ("monthly.csv", "numbers.csv", "sample.csv", "other_rules.csv", "figure3.png", "figureA1.png"):
        assert (tmp_path / f).stat().st_size > 0
    t = pd.read_csv(tmp_path / "monthly.csv")
    assert np.allclose(t.index_chatgpt + t.index_codex, t.index_total)
    assert len(pd.read_csv(tmp_path / "other_rules.csv")) == 5
