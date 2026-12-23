"""Write a made-up panel for the tests. MADE UP, FOR EXECUTION ONLY: no number from it says anything about ChatGPT use.

  python3 test/make_test_files.py FILE.csv [seed]
"""
import sys

import numpy as np
import pandas as pd


def make(seed=1, orgs=60):
    r = np.random.default_rng(seed)
    out = []
    for i in range(orgs):
        adopt = pd.Timestamp("2023-11-01") + pd.Timedelta(days=int(r.integers(0, 930)))   # some outside the window
        end = pd.Timestamp("2026-04-20")
        if r.random() < 0.2:
            end = min(end, adopt + pd.Timedelta(days=int(r.integers(30, 500))))
        monday = adopt - pd.Timedelta(days=adopt.weekday() + 14)                            # two weeks before adoption
        scale, growth = r.lognormal(8, 1), r.uniform(0.005, 0.04)
        for k, w in enumerate(pd.date_range(monday, "2026-04-20", freq="7D")):
            a = scale * np.exp(growth * k) * r.uniform(0.7, 1.3)
            c = a * 0.3 * r.random() if w > pd.Timestamp("2025-08-15") else 0
            blank = r.random() < 0.05
            out.append((f"org{i:03d}", adopt.date(), w.date(), "" if blank else round(a), "" if blank else round(c),
                        int(w <= end), int(i % 10 != 0)))
    return pd.DataFrame(out, columns=["org_id", "adoption_date", "period_start", "chatgpt_output_tokens",
                                      "codex_output_tokens", "workspace_active", "in_analysis_sample"])


if __name__ == "__main__":
    d = make(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    with open(sys.argv[1], "w") as f:
        f.write("# MADE UP, FOR EXECUTION ONLY\n")
        d.to_csv(f, index=False)
