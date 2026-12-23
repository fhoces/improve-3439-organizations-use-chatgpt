# Code for Figure 3 of "How Organizations Use AI: Evidence from ChatGPT"

Chatterji, Holtz, Rakholia, Tambe and Weeratunga, arXiv 2608.12236, version 1 (August 2026), https://arxiv.org/abs/2608.12236.
The authors published the paper. The data are private records of OpenAI, and the code is not published. This folder holds code written from the paper.
**It has never run on OpenAI's records.** It ran only on made-up files that test it. What was improved and how it was checked: [IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

Main output: the output tokens of firms with ChatGPT Enterprise grew sevenfold from June 2025 to March 2026. Firms that had adopted by June 2025 grew fourfold, about half of the growth.

## What each file does

- `code/tokens_growth.py`: from weekly records per organization to monthly tokens by quarter of adoption, the index on June 2025, and the three numbers beside the printed ones.
- `code/figures.py`: draws Figure 3 and Appendix Figure A1 from that output.
- `code/read_figures.py`: reads the paper's two figures off their images and checks them against each other and against the printed numbers. Results: `out/checks_printed.txt` and `out/figure_readings.csv`.
- `test/`: the tests and the maker of made-up files. Result: `test/RESULT.txt`.
- `out/choices.tsv`: every choice the paper leaves open. `out/places.tsv`: where materials were searched for.
- `inputs/SOURCES.tsv`: the paper and the two figure files that were read, with their address.

## Run

Python 3.11 with numpy 1.26.4, pandas 2.2.3, matplotlib 3.10.0 and Pillow 11.0.0. The tests also need pytest 7.4.4. From this folder:

    python3 -m pytest -q test
    python3 code/read_figures.py inputs/arxiv-source out
    python3 code/tokens_growth.py panel.csv result
    python3 code/figures.py result/monthly.csv result

The second line needs the paper's arXiv source, https://arxiv.org/e-print/2608.12236, to download and unpack in `inputs/arxiv-source` (its licence does not allow a copy here).
The third writes `monthly.csv`, `numbers.csv`, `sample.csv` (organizations left after each rule) and `other_rules.csv` (the three numbers when one open choice changes).

## The input file

OpenAI's own layout is not known here. Rename its columns to these. One line per organization and week, all workspaces of an organization added up.

| Column | Content |
|---|---|
| org_id | any label |
| adoption_date | YYYY-MM-DD, start of the ChatGPT Enterprise workspace |
| period_start | YYYY-MM-DD, first day of the week (of the day, with `--unit day`). Weeks may begin on any day, also on each organization's own |
| chatgpt_output_tokens | output tokens of ChatGPT in the period; blank is zero |
| codex_output_tokens | output tokens of Codex in the period; blank is zero |
| workspace_active | optional, 1 or 0; lines with 0 are dropped |
| in_analysis_sample | optional, 1 or 0; used with `--sample flag` |

## Switches

The first value is the default. Reasons are in `out/choices.tsv`.

- `--unit week` or `day`: daily records give exact calendar months.
- `--month-rule prorate`, `start` or `middle`: a week's tokens spread over its days, or all in the month of its first or middle day.
- `--adoption-week count` or `skip`.
- `--last-week cut` or `full`: whether the week of March 31, 2026 is recorded up to that day or whole.
- `--ended keep` or `drop`: organizations whose workspace ended.
- `--sample all` or `flag`.

## How to get the data

The records belong to OpenAI. The paper names no way to ask for them.
