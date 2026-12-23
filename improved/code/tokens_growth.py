"""From weekly records of ChatGPT Enterprise use to Figure 3 of "How Organizations Use AI: Evidence from ChatGPT"
(Chatterji, Holtz, Rakholia, Tambe and Weeratunga, arXiv 2608.12236v1).

Written from the paper. It is not the authors' code. The records are private to OpenAI.

  python3 code/tokens_growth.py PANEL.csv OUTDIR [switches]

Input, one line per organization and week (or day, with --unit day):
  org_id                  an identifier of the organization
  adoption_date           YYYY-MM-DD, the date its ChatGPT Enterprise workspace started
  period_start            YYYY-MM-DD, the first day of the week (or the day); weeks may begin on any day, also on each
                          organization's own
  chatgpt_output_tokens   blank counts as zero (paper, p. 7: weeks with no activity are kept with zero usage)
  codex_output_tokens     same
  workspace_active        optional, 1 or 0; lines with 0 are dropped (paper, p. 7: in the panel while the workspace is active)
  in_analysis_sample      optional, 1 or 0; used only with --sample flag

Output in OUTDIR: monthly.csv (month by cohort, tokens and index), numbers.csv (the three numbers beside the printed
ones), sample.csv (organizations and lines left after each rule).
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

PANEL_START = pd.Timestamp("2024-01-01")   # p. 7: adoption dates range from January 1, 2024
PANEL_END = pd.Timestamp("2026-03-31")     # p. 7: to March 31, 2026
BASE = pd.Period("2025-06", "M")           # note of Figure 3: indexed to June 2025
END = pd.Period("2026-03", "M")            # p. 10: between June 2025 and March 2026
PRINTED = {                                # the paper gives them in words
    "total_multiple": 7.0,                 # p. 10: "sevenfold"
    "fixed_cohort_multiple": 4.0,          # p. 10: "roughly fourfold"
    "fixed_cohort_share_pct": 50.0,        # p. 3: "about half"
}
TOKENS = ["chatgpt", "codex"]
NEEDED = ["org_id", "adoption_date", "period_start", "chatgpt_output_tokens", "codex_output_tokens"]
DEFAULTS = dict(unit="week", month_rule="prorate", adoption_week="count", last_week="cut", ended="keep", sample="all")


def read_panel(path):
    head = pd.read_csv(path, nrows=0, comment="#")
    missing = [c for c in NEEDED if c not in head.columns]
    if missing:
        raise ValueError("columns missing: " + ", ".join(missing))
    df = pd.read_csv(path, comment="#", dtype={"org_id": str})
    for c in ("adoption_date", "period_start"):
        df[c] = pd.to_datetime(df[c], format="%Y-%m-%d")
    for t in TOKENS:
        df[t] = pd.to_numeric(df.pop(t + "_output_tokens")).fillna(0.0)
    check(df)
    return df


def check(df):
    if df[["org_id", "adoption_date", "period_start"]].isna().any().any():
        raise ValueError("a line has no organization, adoption date or period")
    if (df[TOKENS] < 0).any().any():
        raise ValueError("negative tokens")
    if df.duplicated(["org_id", "period_start"]).any():
        raise ValueError("two lines for one organization and period: add up its workspaces first")
    for c in ("workspace_active", "in_analysis_sample"):
        if c in df and not df[c].isin([0, 1]).all():
            raise ValueError(c + " must be 0 or 1")


def build_sample(df, o):
    """The panel of section 3.1, with a count after each rule."""
    log = []

    def note(rule, d):
        log.append((rule, d.org_id.nunique(), len(d)))
        return d

    days = 7 if o["unit"] == "week" else 1
    d = note("records read", df.copy())
    # "first adopted" (note of Figure 3): one date per organization, the earliest
    d["adoption_date"] = d.groupby("org_id").adoption_date.transform("min")
    d = note("adopted from January 1, 2024 to March 31, 2026",
             d[d.adoption_date.between(PANEL_START, PANEL_END)])
    if o["sample"] == "flag":
        if "in_analysis_sample" not in d:
            raise ValueError("--sample flag needs the column in_analysis_sample")
        d = note("marked as in the analysis sample", d[d.in_analysis_sample == 1])
    if "workspace_active" in d:
        d = note("workspace active", d[d.workspace_active == 1])
    d = note("period begins by March 31, 2026", d[d.period_start <= PANEL_END])
    if o["ended"] == "drop":
        # the last seven days, not the last date: weeks may begin on each organization's own day
        last = d.groupby("org_id").period_start.transform("max")
        d = note("workspace still active in the last period", d[last > d.period_start.max() - pd.Timedelta(days=days)])
    # no tokens from before the adoption date (note of Figure 3)
    period_end = d.period_start + pd.Timedelta(days=days - 1)
    after = period_end >= d.adoption_date if o["adoption_week"] == "count" else d.period_start >= d.adoption_date
    d = note("from the adoption date on", d[after])
    return d, pd.DataFrame(log, columns=["rule", "organizations", "lines"])


def to_months(d, o):
    """Put the tokens of each period in calendar months."""
    days = 7 if o["unit"] == "week" else 1
    d = d.copy()
    if o["month_rule"] == "start" or days == 1:
        d["month"] = d.period_start.dt.to_period("M")
        return d
    if o["month_rule"] == "middle":
        d["month"] = (d.period_start + pd.Timedelta(days=3)).dt.to_period("M")
        return d
    # prorate: spread the tokens evenly over the days of the week in which they can have been produced
    first = d[["period_start", "adoption_date"]].max(axis=1)
    last = d.period_start + pd.Timedelta(days=6)
    if o["last_week"] == "cut":
        last = last.clip(upper=PANEL_END)
    n = (last - first).dt.days + 1
    if (n < 1).any():
        raise ValueError("a period with no countable day")
    month_end = first.dt.to_period("M").dt.end_time.dt.normalize()
    n1 = (np.minimum(last, month_end) - first).dt.days + 1
    a, b = d.copy(), d.copy()
    a["month"] = first.dt.to_period("M")
    b["month"] = last.dt.to_period("M")
    for t in TOKENS:
        a[t] = d[t] * n1 / n
        b[t] = d[t] * (n - n1) / n
    return pd.concat([a, b[n1 < n]], ignore_index=True)


def by_cohort(m):
    """Monthly tokens by quarter of first adoption, indexed to the June 2025 total of both products."""
    m = m.assign(cohort=m.adoption_date.dt.to_period("Q"))
    t = m[(m.month >= BASE) & (m.month <= END)].groupby(["month", "cohort"])[TOKENS].sum()
    if t.empty or BASE not in t.index.get_level_values(0) or END not in t.index.get_level_values(0):
        raise ValueError("no tokens in June 2025 or in March 2026")
    full = pd.MultiIndex.from_product([pd.period_range(BASE, END, freq="M"),
                                       sorted(t.index.get_level_values(1).unique())], names=["month", "cohort"])
    t = t.reindex(full, fill_value=0.0).reset_index()
    t["total"] = t[TOKENS].sum(axis=1)
    base = t.loc[t.month == BASE, "total"].sum()
    if base <= 0:
        raise ValueError("no tokens in June 2025")
    for c in TOKENS + ["total"]:
        t["index_" + c] = t[c] / base
    return t


def three_numbers(t, col="total"):
    """The growth multiple, that of firms adopted by the base quarter, and their share of the growth.
    t: one line per month and cohort, with the column col in any unit."""
    old = t.cohort <= pd.Period(BASE.to_timestamp(), "Q")
    s = lambda month, who: t.loc[(t.month == month) & who, col].sum()
    every = pd.Series(True, index=t.index)
    t0, t1, c0, c1 = s(BASE, every), s(END, every), s(BASE, old), s(END, old)
    return {
        "total_multiple": t1 / t0,
        "fixed_cohort_multiple": c1 / c0,
        "fixed_cohort_share_pct": 100 * (c1 - c0) / (t1 - t0) if t1 != t0 else np.nan,
    }


def compare(num):
    rows = [(k, v, PRINTED[k], 100 * (v / PRINTED[k] - 1)) for k, v in num.items()]
    r = pd.DataFrame(rows, columns=["number", "computed", "printed", "difference_pct"])
    ok = abs(num["total_multiple"] / PRINTED["total_multiple"] - 1) <= 0.04
    return r, "main output within 4 percent of the printed sevenfold: " + ("yes" if ok else "no")


def run(df, **switches):
    o = {**DEFAULTS, **switches}
    d, log = build_sample(df, o)
    t = by_cohort(to_months(d, o))
    return t, three_numbers(t), log


def main(argv=None):
    p = argparse.ArgumentParser(description="Figure 3 from weekly records")
    p.add_argument("panel")
    p.add_argument("outdir")
    p.add_argument("--unit", choices=["week", "day"], default=DEFAULTS["unit"])
    p.add_argument("--month-rule", choices=["prorate", "start", "middle"], default=DEFAULTS["month_rule"])
    p.add_argument("--adoption-week", choices=["count", "skip"], default=DEFAULTS["adoption_week"])
    p.add_argument("--last-week", choices=["cut", "full"], default=DEFAULTS["last_week"])
    p.add_argument("--ended", choices=["keep", "drop"], default=DEFAULTS["ended"])
    p.add_argument("--sample", choices=["all", "flag"], default=DEFAULTS["sample"])
    a = vars(p.parse_args(argv))
    panel, outdir = a.pop("panel"), a.pop("outdir")
    df = read_panel(panel)
    t, num, log = run(df, **a)
    os.makedirs(outdir, exist_ok=True)
    t.to_csv(os.path.join(outdir, "monthly.csv"), index=False)
    log.to_csv(os.path.join(outdir, "sample.csv"), index=False)
    table, verdict = compare(num)
    table.to_csv(os.path.join(outdir, "numbers.csv"), index=False)
    # the same three numbers under each other rule the paper leaves open, one change at a time
    alt = []
    for k, vs in dict(month_rule=["prorate", "start", "middle"], adoption_week=["count", "skip"],
                      last_week=["cut", "full"], ended=["keep", "drop"]).items():
        for v in vs:
            if v != a[k]:
                alt.append({"switch": k, "value": v, **run(df, **{**a, k: v})[1]})
    pd.DataFrame(alt).to_csv(os.path.join(outdir, "other_rules.csv"), index=False)
    print(table.to_string(index=False))
    print(verdict)


if __name__ == "__main__":
    sys.exit(main())
