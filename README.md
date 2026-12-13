# CS 423 — Computer Architecture — Homework Assignments (Fall 2026)

Bilkent University · Instructor: A. Giray Yağlıkçı

This repository contains the homework handouts and starter code. All
assignments run on the gem5 simulator inside the pinned course Docker image.

## Environment setup (once)

```sh
docker pull s4lbot/cs423-gem5:v25.1.0.1
```

The image contains everything you need — gem5 v25.1.0.1 (prebuilt RISC-V
binary + its exact source tree under /opt/gem5), the riscv64 cross toolchain,
and plotting libraries. **No homework content is inside the image**: you mount
this repository into the container, so `git pull` always gets you the latest
assignment files without re-downloading the image.

If you cannot pull the image, `docker/build.sh` rebuilds it from source
(30–60 min, one time).

## Working on a homework

```sh
git pull                      # get the latest assignment state
cd hw1
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/hw -w /hw \
    s4lbot/cs423-gem5:v25.1.0.1 bash scripts/smoke_test.sh
```

Each `hwN/` directory contains `handout.pdf` (read this first) and the
starter files it describes. Results you generate stay on your machine, in
your working copy.

`bonus1/` (critical paper reviews) needs no Docker: read `bonus1/handout.pdf`
and write each review in `bonus1/review-template.tex`. The paper list is on the
course website: https://sal-research.github.io/comparch-fall-2026/homeworks.html#bonus-papers

`hw3/` (DRAM and memory scheduling) runs the Ramulator 2.1 simulator, which is in
a newer tag of the same image: `docker pull s4lbot/cs423-gem5:v25.1.0.2`. Read
`hw3/handout.pdf` first; `hw3/README.md` has the commands.

`hw4/` (DRAM refresh and read disturbance) also runs Ramulator 2.1 in the
`v25.1.0.2` image. Read `hw4/handout.pdf` first; `hw4/README.md` has the commands.

## Policies

See each handout: GenAI policy, late policy (10%/week), individual work —
no partners. Submission is via Moodle.

## Questions

Each homework has a discussion category on the course website's GitHub
Discussions, e.g. HW1: https://github.com/SAL-Research/comparch-fall-2026/discussions/categories/hw1
