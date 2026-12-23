# Improvement report: How Organizations Use AI

| | |
|---|---|
| Study | How Organizations Use AI: Evidence from ChatGPT |
| Authors | Aaron Chatterji, David Holtz, Neel Rakholia, Prasanna Tambe and Gawesha Weeratunga, 2026 |
| Version used | arXiv 2608.12236, version 1, August 2026, https://arxiv.org/abs/2608.12236 |
| Census score before | 3 of 7: code and data not published; the data are OpenAI's private records |
| Census score after | 4 of 7: code now exists, and it cannot run without OpenAI's records; mark "our code" |
| Date | 23 December 2026 |
| Done by | Claude Opus 5.6, under the census project's improvement protocol |
| Cost | 3.22 dollars at API list prices: 1.89 for the searches, the code and its checks and 1.33 for the second check and this repository |

## 1. Summary
The authors published the paper, without code, and the records of ChatGPT Enterprise use are private to OpenAI. This repository adds code, written from the paper, from weekly records per firm to Figure 3 and its sevenfold growth. The new score means that the calculation is now written down and tested on made-up files; the sevenfold growth has not been recomputed from data.

## 2. What the authors published
The paper and its arXiv source: text, tables and figures as images.

Searched for more on 23 December 2026: arXiv, the pages of two authors, GitHub, DataCite (which covers Harvard Dataverse, openICPSR, Zenodo and Dryad), Zenodo, Hugging Face, OpenAI's Signals pages and the source of the companion paper on Codex. No code or data was found. OpenAI's public Signals download is about use by individuals. The page of the NBER Summer Institute refused the script, one address tried for the first author did not answer, and OSF was not asked. The list is in `improved/out/places.tsv`.

## 3. What was improved
- The calculation behind Figure 3 (`improved/code/tokens_growth.py`): which organizations and weeks count, tokens from the adoption date on, weeks put in months, cohorts by quarter of adoption, the index on June 2025. It gives the three numbers of the text beside the printed ones, and again with each open choice changed.
- Figure 3 and Appendix Figure A1 drawn from that output (`improved/code/figures.py`).
- A reading of the paper's two figures from their images (`improved/code/read_figures.py`), to check the paper's numbers against each other.

## 4. How it was checked
- 63 tests on made-up files, all passed (`improved/test/RESULT.txt`). The three numbers equal those of a second calculation, day by day, under all 48 combinations of the switches, with calendar weeks and with weeks that begin on each organization's own day. No number from these files is reported.
- Twenty-five deliberate errors were put into the code. Twenty-one were caught at once. The other four were not, so a test was added for them, and all 25 are now caught.
- The last step of the code, run on the values plotted in Figure 3, gives 7.01, 4.00 and 49.9 percent. The paper says sevenfold, roughly fourfold and about half (PDF pages 3 and 10).
- Figure A1 shows ChatGPT and Codex apart. Their sum equals Figure 3 in each of the seven months where Codex can be read, within 0.004 on a scale from 1 to 7 (`improved/out/checks_printed.txt`).
- These two checks use the authors' figures, which are the result itself. They show that the paper agrees with itself, not that the result follows from the data. They add nothing to the score.
- Figure A1 (PDF page 55) also shows the split by product. Read off the image, Codex is 14 percent of the output tokens of the ten months together, 34 percent of those of March 2026 and 40 percent of the growth since June 2025. ChatGPT alone grew 4.6 times.

A second agent, which did not write the code, checked it on the same day:
- It ran everything again and got the same files.
- It read the two figures with separate code and got the same values within 0.03 on a scale from 1 to 7. The images in the arXiv source are identical, pixel by pixel, to those in the PDF.
- It found one error and corrected it. With weeks that begin on each organization's own adoption day, the switch that leaves out ended workspaces also left out most active organizations. The default result does not use that switch. Tests for such weeks were added; they fail on the earlier code.
- It put twelve more deliberate errors into the code. Eleven were caught, and the twelfth changes no result.

## 5. What it does not do
- It does not recompute the sevenfold growth. That needs OpenAI's records.
- It does not cover the comparison with other public firms (Figures 2 and 4, Tables 1 to 4), the use by job and seniority (Figures 5 and 6) or by task (Figures 7 to 10).
- It does not say how much AI use grew in the United States. The paper does not say in which countries the firms of Figure 3 are.

## 6. Choices the paper does not state
- How weekly records become months. The default spreads each week over its days. The totals plotted in Figure 3 grow more smoothly per calendar day than per whole week, which speaks against whole weeks with one first day for all firms. It does not rule out whole weeks that begin on each firm's own adoption day. This is an inference.
- What happens to the week of adoption, to the last week of the panel, and to organizations whose workspace ended. The defaults count them up to the dates the paper gives.
- What "analysis sample" means in the note of Figure 3. The default is every organization of the panel.
- All 13 choices are in `improved/out/choices.tsv`. Five can be changed with a switch.

## 7. How to get the data
- The records of ChatGPT Enterprise use: held by OpenAI. The paper names no way to ask for them. Not requested in this work.
- The repository holds no data, only values read off the paper's figures. The figures themselves are not copied: the arXiv licence of the paper does not allow it.

## 8. How to run it
Python 3.11, numpy 1.26.4, pandas 2.2.3, matplotlib 3.10.0, Pillow 11.0.0; pytest 7.4.4 for the tests. From the folder `improved/`:

    python3 -m pytest -q test
    python3 code/read_figures.py inputs/arxiv-source out
    python3 code/tokens_growth.py panel.csv result
    python3 code/figures.py result/monthly.csv result

The second line needs the paper's arXiv source, to download. The last two need OpenAI's records.
The layout of the input file and the switches are in `improved/README.md`.

## 9. Files
- `improved/code/`: the scripts. `improved/test/`: the tests. `improved/out/`: the checks, the values read off the figures, the choices and the places searched. `improved/inputs/`: the addresses of the files that were read.
- Nothing of the authors is here: they published no code or data, and the paper is at the address above.
