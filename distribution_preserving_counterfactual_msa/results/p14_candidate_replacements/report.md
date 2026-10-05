# P14 — Build candidate counterfactual replacements: report

Candidates generated exactly as in `interventions/CANDIDATE_SPEC.md` (δ = 0.4, ε = 0.4), run `logs/p14_candidate_replacements/candidates_20261005T171133Z_seed0`, commit `1fdedd1ec19b`. Candidate sources: usable training rows only.

| Modality | Split | n | S1 same video | Same video (any stage) | Fallback S3–S5 | Weak match | Median distance (random) | Distinct candidates (max reuse) | True flip rate |
|---|---|---:|---:|---:|---:|---:|---|---|---:|
| text | train | 1367 | 0.49 | 0.49 | 0.002 | 0.18 | 34.24 (38.84) | 235 (51) | 0.92 |
| text | valid | 455 | 0.52 | 0.53 | 0.002 | 0.18 | 34.21 (38.66) | 174 (25) | 0.86 |
| text | test | 457 | 0.51 | 0.51 | 0.007 | 0.19 | 34.30 (38.87) | 156 (18) | nan |
| audio | train | 1367 | 0.31 | 0.34 | 0.042 | 0.13 | 5.77 (7.69) | 197 (127) | 0.70 |
| audio | valid | 455 | 0.34 | 0.36 | 0.031 | 0.14 | 5.89 (7.81) | 118 (31) | 0.67 |
| audio | test | 457 | 0.35 | 0.39 | 0.046 | 0.13 | 5.69 (7.67) | 118 (47) | nan |
| visual | train | 1367 | 0.47 | 0.47 | 0.003 | 0.21 | 17.88 (26.30) | 245 (45) | 0.82 |
| visual | valid | 455 | 0.46 | 0.46 | 0.002 | 0.21 | 17.43 (26.65) | 163 (14) | 0.78 |
| visual | test | 457 | 0.47 | 0.47 | 0.007 | 0.23 | 17.89 (27.79) | 164 (14) | nan |

True flip rate (sign of the candidate's target label differs from the original's) is computed on train/valid originals only; test originals are evaluated in P17.

## Supplementary S2 examples (2 random test originals per modality, fixed seed)

| Target | Original ID | Candidate ID | Original label | CF label | Distance | Matching score | Stage |
|---|---|---|---:|---:|---:|---:|---|
| text | `video_0046$_$0053` | `video_0045$_$0099` | -0.2 | +0.8 | 26.92 | 0.785 | S2_cross_video |
| text | `video_0055$_$0030` | `video_0055$_$0029` | -0.8 | +1.0 | 40.54 | 0.577 | S1_same_video |
| audio | `video_0029$_$0001` | `video_0029$_$0014` | -0.2 | +0.6 | 5.69 | 0.761 | S1_same_video |
| audio | `video_0045$_$0051` | `video_0045$_$0027` | +0.0 | +0.4 | 4.87 | 0.818 | S1_same_video |
| visual | `video_0031$_$0020` | `video_0031$_$0031` | -0.4 | +1.0 | 43.44 | 0.267 | S1_same_video |
| visual | `video_0048$_$0003` | `video_0023$_$0001` | -1.0 | +0.6 | 18.15 | 0.794 | S2_cross_video |

Per-original logs: `candidates.csv` (ids, stage/fallback, distance, matching score, weak-match flag, random reference). Frozen selection probes: `selection_probes.json`.
