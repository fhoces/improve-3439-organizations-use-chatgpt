# Improvement of "How Organizations Use AI: Evidence from ChatGPT" (Chatterji, Holtz, Rakholia, Tambe and Weeratunga)

arXiv 2608.12236, version 1, August 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, from weekly records of each firm's ChatGPT Enterprise use to Figure 3, the sevenfold growth of output tokens.
It has not run on OpenAI's records, which are private. It also holds checks of the paper's two token figures against each other.
Everything is in `improved/`. It holds no records of OpenAI and none of the authors' files.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2608.12236. Its LaTeX source, needed only to read the figures again: https://arxiv.org/e-print/2608.12236.
  The authors published no code. Section 2 of the report lists the places searched.
- **The records of ChatGPT Enterprise use**: private, held by OpenAI. The paper names no way to ask for them.

## Running

Python 3.11 with numpy 1.26.4, pandas 2.2.3, matplotlib 3.10.0 and Pillow 11.0.0; pytest 7.4.4 for the tests. From `improved/`:

    python3 -m pytest -q test                               # made-up files, a few seconds
    python3 code/read_figures.py inputs/arxiv-source out    # needs the paper's LaTeX source, unpacked there
    python3 code/tokens_growth.py panel.csv result          # needs OpenAI's records
    python3 code/figures.py result/monthly.csv result

The layout of the input file and the switches are in `improved/README.md`.
