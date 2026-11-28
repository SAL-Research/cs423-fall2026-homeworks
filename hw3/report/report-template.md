# CS 423 HW3 report template

The report is REQUIRED and is how every task is graded: an answer, number, table or plot that is not in the report
earns no points, and a submission without a report is not graded. Save it as `hw3/report.pdf` (top of `hw3/`, next to
`reproduce.sh`), made with any tool on your host machine (LaTeX, Word or Google Docs export, pandoc, ...). This template is Markdown
only for convenience: a Markdown or Word file is not accepted, only `report.pdf`. Keep the
section structure below. Page guide: 6 to 10 pages including tables and plots (a guideline, not a limit).

`python3 scripts/tables.py` prints every table below as Markdown (`reproduce.sh` writes them to `tables.md`); paste
the rows each question asks for, then write your explanations. Put every plot into the PDF as an image: save it as a PNG file from your plot
script (run by `scripts/analysis.sh`) and insert that file into your document (in Markdown, for example,
`![Marking-cap sweep, mix M](../cap_sweep.png)` from `report/`, then `pandoc report.md -o ../report.pdf`). A plot that
is only a separate file in your submission is not part of the report.

Every question in the handout states the form of the answer it expects (for example [numbers], [table], [plot],
[paragraph], [code]). For every number, show the arithmetic and name the result files you used.
"FR-FCFS" means the given `FRFCFS-Textbook` (the default scheduler). For a [code] answer, name the file and say in
one or two sentences what you wrote (the file itself is graded). Label every table column with the tool name.

## Checklist (fill in; missing items can block grading)

- [ ] GenAI disclosure at the end of this report, consistent with `AI_USAGE.md` (`None.` or one row per use).
- [ ] Reproducibility statement (Section 6) and a `reproduce.sh` that ran from a fresh unzip of my submission.

---

## 0. Setup

- Docker image and tag, host operating system and CPU architecture.
- The output line of the smoke test (`python3 scripts/run_sim.py --workloads libquantum`).

## 1. Task 1: bring-up and characterization

- 1.1 The numbers with their arithmetic.
- 1.2 The table of 12 workloads (IPC, MPKI, row-hit rate) and the intensity x locality grid.
- 1.3 Your predictions (written BEFORE you ran the closed-row runs, or before you looked at their results; say which), the measured table, your explanation.

## 2. Task 2: address mapping

- 2.1 What you wrote (the bit order, in one line) and the IPC and row-hit rate of milc, lbm and GemsFDTD.
- 2.2 The table (six workloads x five configurations: IPC and row-hit rate).
- 2.3 Your explanation for the two workloads (one gains, one loses).

## 3. Task 3: FCFS, FR-FCFS and metrics

- 3.1 What you wrote (one or two sentences) and the IPC of each core.
- 3.2 The file (`scripts/metrics.py`) and one sentence on what you wrote, and the table of three mixes x {FCFS, FR-FCFS (`FRFCFS-Textbook`)}: NTT per core, ANTT, STP,
  maximum slowdown, unfairness.
- 3.3 Hog and victim in mixes P and V, with your reasons.

## 4. Task 4: PAR-BS batching

- 4.1 What you implemented (marking and priority order: one or two sentences each).
- 4.2 The table (mixes P and M x {FR-FCFS (`FRFCFS-Textbook`), PAR-BS}, the columns of 3.2) and your summary.
- 4.3 Mix P: which cores PAR-BS slows more and which less than FR-FCFS, and why.
- 4.4 The marking-cap sweep on mix M (plot) and your explanation of both ends.

## 5. Bonus: your own mapper or scheduler (optional; if you did not do it, keep this heading and write "Not attempted.")

- The idea and its rationale tied to your findings in Tasks 2 to 4, the file name, the bit layout (mapper) or the
  priority rule (scheduler), the table of results of at least two variants next to the baselines, and an honest
  analysis of where it loses.

## 6. Reproducibility statement

- The command you ran (`bash reproduce.sh` in the container) and anything non-standard.

## GenAI disclosure

State what GenAI assistance you used and for which parts, as the course policy requires. Keep this consistent with
`AI_USAGE.md`.
