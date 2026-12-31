# How Energy, Entropy, and Coherence Sustain the Flow of Life: code

[繁體中文](README.zh-TW.md)

Simulation code for the paper by Chun-Chih Chou
([preprint on Zenodo](https://doi.org/10.5281/zenodo.24143219)). It implements the fourteen
relations of the formal model, reproduces the simulated figures (4, S1, S2), and
checks the numbers in the calibration section. Figures 1–3 of the paper are
conceptual drawings and are not generated here.

All simulation parameters are illustrative. Reproducing a figure shows that the
code matches the paper, not that the model is empirically correct.

![Figure 4](figures/figure_4_hysteresis.png)

## How to read the model

- **Keeping up is about being connected, not about ability.** Someone who joins a
  conversation midway hears the same words as everyone else but has nothing to
  attach them to: coherence C starts low. If the topic is familiar (small
  mismatch), they catch up after a while. If it is moderately hard, they stay lost
  until someone fills in enough of what came before. Even very capable people need
  time to adapt to a new environment.
- **Whether a review works depends on how far track has been lost, not on the
  clock.** When someone is just beginning to fall behind, a short review is enough.
  Once track is lost completely, the same review fails and a larger reconstruction
  is needed.
- **Overload also ends in losing track.** Fatigue adds to mismatch through the
  physiological layer (relation 8), and load beyond capacity makes coherence
  collapse. The paper describes this path in words; the simulations here do not
  include it.
- **Errors that add up to more than 1 mean complete mismatch.** The three layers of
  relation 8 act on C through its target, which cannot go below 0, so prediction
  error itself stays within 0–1. Nothing is more lost than completely lost.

## Run it

Written for Python 3.10 or later; tested on 3.13.

```
pip install -r requirements.txt
python reproduce.py
python -m unittest
```

`reproduce.py` rewrites `figures/` and `data/` and prints the check values.

## Contents

| File | What it holds |
|---|---|
| `flowmodel/relations.py` | The fourteen relations, plus Gibbs free energy and effective work |
| `flowmodel/coherence.py` | Coherence dynamics, potential, steady states, and the 50-minute lesson (Figure 4) |
| `flowmodel/classroom.py` | Extension: the same lesson for a class that differs in sensitivity |
| `flowmodel/schoolday.py` | The early simplified 6-hour school day (Figures S1, S2) |
| `flowmodel/calibration.py` | Calibration of k, s, λ and η |
| `tests/test_paper.py` | Checks against numbers printed or plotted in the paper |

## Where the parameter values come from

- **Figure 4:** the paper gives most of the values. The initial coherence (0.85),
  the mismatch of the easy content (0.15) and that of the short reviews (0.3) were
  recovered from the figure, together with the 0.1-minute Euler steps. The curves
  match the points read off the figure to within 0.015.
- **Figure S1:** the printed formula, 0.26 + 0.12 × PE, ends at 25.6% and 2.0%,
  while the figure is labelled 24.7% and 1.6%. Coefficients of about 0.2634 and 0.1176, which round to the printed ones, give the labelled
  values, so the figures here use those (`FITTED`). They are a reconstruction. The
  printed ones are kept as `PRINTED`.

## Extension: a whole class

![Whole class](figures/classroom.png)

This is not in the paper. It repeats the Figure 4 lesson for 1000 simulated
students who differ only in sensitivity s (normal, mean 1.0, SD 0.2, limited to
the paper's 0.3–2.1). The shape and SD are assumptions, so read the pattern, not
the percentages:

- The class splits in two. Without a review, nobody ends with coherence between
  0.3 and 0.7.
- An early short review keeps more students than the same review given late,
  which barely helps. Both patterns hold for SDs of 0.1, 0.2 and 0.3.
- Students keep up to a sensitivity of about 0.98 with no review, 0.99 with a late
  short one, 1.16 with an early short one and 1.31 with a late long one. The
  average student (s = 1) sits next to the first limit, which is why just over
  half the class falls behind without a review.
- The late long review looks best partly because the lesson ends soon after it.
  Above s ≈ 1.16 (0.636 / 0.55) ordinary content has no stable high state, so
  those students are still falling behind at the bell.

## Notes on the model's behavior

- **Bistable range:** with γ = 0.25, α = 2, θ = 0.5, both states are stable for
  mismatch between 0.364 and 0.636 (`figures/bifurcation.png`).
- **Tipping point:** it is the unstable steady state, which moves with mismatch
  and equals θ only at mismatch 0.5. At mismatch 0.55 it is at C ≈ 0.55.
- **Late review:** the two late reviews in Figure 4 differ in both length and
  depth. By minute 25 track is completely lost (C ≈ 0.2). From there the
  shortest review that works is 5 minutes at mismatch 0.1, or 14 minutes at
  mismatch 0.3.
- **Relative prediction error:** prediction error is a relative value on 0–1.
  Crowding data fix only the product k·b = 0.119. The paper and this code use k = 1
  and b = 0.119, so in the calibration prediction error equals mismatch and can be
  read directly on the 0–1 scale. Setting k = 1 is a convention: full prediction
  error doubles subjective time. The paper as first posted used k = 0.119 and b = 1,
  with prediction error proportional to mismatch. The product is the same, and so
  are the multipliers (1.48 at 4 persons/m²).
- **Upper limit:** prediction error reaches 1 at about 8.4 persons/m² for s = 1 or
  6.5 for s = 1.3. Beyond that this code keeps the multiplier at 2, while the
  formula 1 + k·s·b·ρ on its own keeps rising.
- **Calibration versus dynamics:** the calibration sets prediction error equal to
  mismatch. The coherence equation, with its illustrative parameters, does not:
  at 4 persons/m² it settles at a multiplier of 1.14 (keeping up) or 1.84
  (falling behind), and the calibrated 1.48 lies between the two.

## Use of AI

The core theory, concepts, and main directions of revision were proposed by the
author. Anthropic's Claude assisted in writing the code and tests, producing
figures, and writing the documentation. All content was reviewed by the author, who
bears final responsibility. The AI is not listed as an author.
