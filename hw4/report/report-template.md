# CS 423 HW4 report template

The report is REQUIRED and is how every task is graded: an answer, number, table or plot that is not in the report
earns no points, and a submission without a report is not graded. Save it as `hw4/report.pdf` (top of `hw4/`, next to
`reproduce.sh`), made with any tool on your host machine (LaTeX, Word or Google Docs export, pandoc, ...). This
template is Markdown only for convenience: only `report.pdf` is accepted. Keep the section structure below. Page
guide: 4 to 6 pages including tables and plots (a guideline, not a limit).

`python3 scripts/tables.py` prints every table below as Markdown (`reproduce.sh` writes them to `tables.md`); paste
the rows each question asks for, then write your explanations. Put the figure of Q3.2 into the PDF as an image:
`python3 scripts/plot_task3.py` writes `report/fig_task3_slowdown.png` (and `.pdf` for LaTeX); insert one of them.

Every question in the handout states the form of the answer it expects (for example [numbers with formulas], [table + paragraph], [plot],
[paragraph], [code]). A [paragraph] has about 120 words; this is a soft limit (no deduction for a longer answer,
and no extra points either). For every number, show the arithmetic and name the result files you used. For a [code] answer,
name the file and say in one or two sentences what you wrote (the file itself is graded).

## Checklist (fill in; missing items can block grading)

- [ ] GenAI disclosure at the end of this report, consistent with `AI_USAGE.md` (`None.` or one row per use).
- [ ] Reproducibility statement (Section 5) and a `reproduce.sh` that ran from a fresh unzip of my submission.

---

## 0. Setup

- Docker image and tag, host operating system and CPU architecture.
- The last output line of the smoke test (`python3 scripts/run_sim.py --workload hammer`).

## 1. Task 1: the cost of refresh

- 1.1 The three fractions, with the arithmetic.
- 1.2 (a) The table (IPC of each core; refresh 1x, 2x, 4x: slowdown against refresh off). (b) and (c) Your comparison
  and explanation, with numbers from the result files (about 120 words).

## 2. Task 2: the activation budget

- 2.1 (a) and (b), with the arithmetic.
- 2.2 (a) The table (mix Y and the hammer trace). (b) and (c) Your answers (about 120 words).

## 3. Task 3: PARA as N_RH falls

- 3.1 The four values of p (exact and rounded), with the arithmetic.
- 3.2 The figure from `python3 scripts/plot_task3.py`, with a caption.
- 3.3 (a) The table. (b) and (c) Your explanation (about 120 words).
- 3.4 (a) and (b).

## 4. Task 4: RowPress-aware PARA

- 4.1 (a) w and q for the three open times, with the arithmetic. (b) The file and one or two sentences on what you wrote.
- 4.2 (a) The table of the four runs. (b) and (c) Your comparison and explanation (about 120 words).
- 4.3 Your proposal (about 120 words).

## 5. Reproducibility statement

- The command you ran (`bash reproduce.sh` in the container) and anything non-standard.

## GenAI disclosure

State what GenAI assistance you used and for which parts, as the course policy requires. Keep this consistent with
`AI_USAGE.md`.
