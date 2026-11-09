# P29 — Qualitative analysis: main version (RQ1, RQ3, RQ4)

Run `qualitative_20261109T160303Z_seed0` · commit `f20bcb8581e4` · rule `analysis/QUALITATIVE_SELECTION_SPEC.md`, pre-registered in `7f24c6f` before any example was selected · the other version: [all_rq/report.md](all_rq/report.md).

## What this is

- **48 examples** of the proposed distribution-preserving replacement on the CH-SIMS test set (457 rows), chosen by a fixed rule, not by whether they support a hypothesis: for each category, stratum and pole, 3 units drawn at random from the top or bottom decile (or from the class, for success), each draw with its own seed.
- Categories: **CMC** High / low CMC; **SHF** High / low distribution shift; **WCG** High / low weight–contribution disagreement.
- The examples **illustrate**; they test nothing and cannot support or refute H1–H4. CMC is a counterfactual contribution estimate and WCG an agreement diagnostic (SR4).
- Main version (supervisor decision 4): success and leakage categories and every RQ2 quantity are left out.
- Labels and transcripts are not in the repository. A git-ignored companion (`data/processed/p29_qualitative_analysis/example_content.csv`) has them for a human reader.

## Pools, thresholds and draws

| Category | Stratum | Pool | Pole | Threshold | In pole | Drawn |
|---|---|---:|---|---:|---:|---|
| CMC | Text | 457 | high | +0.9333 | 46 | `video_0038$_$0032`, `video_0038$_$0020`, `video_0055$_$0030` |
| CMC | Text | 457 | low | -0.3742 | 46 | `video_0048$_$0022`, `video_0045$_$0047`, `video_0041$_$0017` |
| CMC | Audio | 457 | high | +0.1024 | 46 | `video_0054$_$0137`, `video_0006$_$0015`, `video_0024$_$0091` |
| CMC | Audio | 457 | low | -0.0797 | 46 | `video_0011$_$0020`, `video_0056$_$0060`, `video_0025$_$0053` |
| CMC | Visual | 457 | high | +0.5110 | 46 | `video_0054$_$0040`, `video_0051$_$0038`, `video_0050$_$0010` |
| CMC | Visual | 457 | low | -0.2244 | 46 | `video_0045$_$0089`, `video_0053$_$0038`, `video_0009$_$0011` |
| SHF | Text | 457 | high | +2.3676 | 46 | `video_0023$_$0007`, `video_0027$_$0008`, `video_0037$_$0017` |
| SHF | Text | 457 | low | -6.2152 | 46 | `video_0056$_$0080`, `video_0058$_$0004`, `video_0040$_$0025` |
| SHF | Audio | 457 | high | +0.6309 | 46 | `video_0056$_$0063`, `video_0054$_$0106`, `video_0022$_$0007` |
| SHF | Audio | 457 | low | -1.2771 | 46 | `video_0038$_$0042`, `video_0011$_$0017`, `video_0039$_$0005` |
| SHF | Visual | 457 | high | +2.6560 | 46 | `video_0026$_$0020`, `video_0041$_$0031`, `video_0054$_$0037` |
| SHF | Visual | 457 | low | -4.4248 | 46 | `video_0038$_$0009`, `video_0016$_$0033`, `video_0025$_$0013` |
| WCG | Gating | 457 | high | 0.3627 | 46 | `video_0024$_$0082`, `video_0047$_$0044`, `video_0015$_$0035` |
| WCG | Gating | 457 | low | 0.1076 | 46 | `video_0010$_$0037`, `video_0003$_$0006`, `video_0025$_$0017` |
| WCG | Attention | 457 | high | 0.3536 | 46 | `video_0043$_$0026`, `video_0022$_$0019`, `video_0011$_$0021` |
| WCG | Attention | 457 | low | 0.1030 | 46 | `video_0016$_$0016`, `video_0046$_$0053`, `video_0035$_$0035` |

## CMC — High / low CMC

| Code | Test id | Selection score (pctl) | Candidate (stage; flags) | Error before → after | CMC (5-seed mean ± SD) | Δd₅ (pctl) | WCG gating / attention (pctl) |
|---|---|---|---|---|---|---|---|
| `CMC-T-H1` | `video_0038$_$0032` | +1.077 (p93) | `video_0038$_$0017` (S1_same_video; same video) | 0.084 → 1.161 | +1.077 (+0.901 ± 0.211) | +2.20 (p90) | 0.470 (p99) / 0.385 (p95) |
| `CMC-T-H2` | `video_0038$_$0020` | +1.118 (p95) | `video_0038$_$0013` (S1_same_video; same video, weak match) | 0.000 → 1.118 | +1.118 (+1.274 ± 0.137) | -2.89 (p36) | 0.222 (p50) / 0.307 (p78) |
| `CMC-T-H3` | `video_0055$_$0030` | +1.237 (p97) | `video_0055$_$0029` (S1_same_video; same video, weak match) | 0.040 → 1.277 | +1.237 (+1.022 ± 0.205) | +4.28 (p96) | 0.338 (p85) / 0.306 (p78) |
| `CMC-T-L1` | `video_0048$_$0022` | -0.841 (p2) | `video_0046$_$0016` (S2_cross_video) | 1.182 → 0.341 | -0.841 (-0.938 ± 0.218) | +1.18 (p82) | 0.123 (p14) / 0.189 (p40) |
| `CMC-T-L2` | `video_0045$_$0047` | -0.448 (p8) | `video_0045$_$0067` (S1_same_video; same video) | 0.508 → 0.061 | -0.448 (-0.407 ± 0.191) | -2.63 (p38) | 0.346 (p85) / 0.103 (p10) |
| `CMC-T-L3` | `video_0041$_$0017` | -0.519 (p7) | `video_0047$_$0006` (S2_cross_video; weak match) | 1.096 → 0.577 | -0.519 (-0.436 ± 0.145) | -1.96 (p45) | 0.302 (p76) / 0.217 (p48) |
| `CMC-A-H1` | `video_0054$_$0137` | +0.114 (p92) | `video_0054$_$0084` (S1_same_video; same video) | 0.188 → 0.302 | +0.114 (+0.117 ± 0.020) | -1.53 (p6) | 0.182 (p34) / 0.356 (p90) |
| `CMC-A-H2` | `video_0006$_$0015` | +0.158 (p97) | `video_0023$_$0054` (S2_cross_video) | 0.000 → 0.158 | +0.158 (+0.136 ± 0.087) | -0.14 (p47) | 0.049 (p1) / 0.115 (p13) |
| `CMC-A-H3` | `video_0024$_$0091` | +0.223 (p99) | `video_0024$_$0099` (S1_same_video; same video, weak match) | 0.832 → 1.055 | +0.223 (+0.245 ± 0.031) | -2.15 (p3) | 0.180 (p34) / 0.229 (p53) |
| `CMC-A-L1` | `video_0011$_$0020` | -0.082 (p9) | `video_0043$_$0045` (S2_cross_video; highly reused) | 0.462 → 0.381 | -0.082 (-0.077 ± 0.009) | -1.04 (p15) | 0.348 (p85) / 0.143 (p23) |
| `CMC-A-L2` | `video_0056$_$0060` | -0.080 (p10) | `video_0038$_$0014` (S2_cross_video) | 0.193 → 0.113 | -0.080 (-0.029 ± 0.043) | +0.86 (p94) | 0.057 (p2) / 0.208 (p45) |
| `CMC-A-L3` | `video_0025$_$0053` | -0.090 (p7) | `video_0054$_$0024` (S2_cross_video) | 0.374 → 0.285 | -0.090 (-0.059 ± 0.019) | -0.65 (p24) | 0.135 (p16) / 0.066 (p4) |
| `CMC-V-H1` | `video_0054$_$0040` | +0.626 (p95) | `video_0054$_$0177` (S1_same_video; same video, highly reused) | 0.963 → 1.589 | +0.626 (+0.638 ± 0.187) | +1.17 (p76) | 0.205 (p42) / 0.091 (p7) |
| `CMC-V-H2` | `video_0051$_$0038` | +0.664 (p97) | `video_0024$_$0034` (S2_cross_video) | 0.187 → 0.851 | +0.664 (+0.675 ± 0.093) | +0.29 (p64) | 0.135 (p17) / 0.205 (p44) |
| `CMC-V-H3` | `video_0050$_$0010` | +0.615 (p94) | `video_0050$_$0012` (S1_same_video; same video, weak match) | 0.601 → 1.216 | +0.615 (+0.532 ± 0.057) | +0.21 (p62) | 0.352 (p87) / 0.277 (p68) |
| `CMC-V-L1` | `video_0045$_$0089` | -0.471 (p2) | `video_0045$_$0010` (S1_same_video; same video, weak match) | 0.530 → 0.059 | -0.471 (-0.167 ± 0.292) | +2.55 (p89) | 0.371 (p91) / 0.297 (p76) |
| `CMC-V-L2` | `video_0053$_$0038` | -0.449 (p3) | `video_0053$_$0020` (S1_same_video; same video, weak match) | 0.682 → 0.233 | -0.449 (-0.408 ± 0.092) | +3.45 (p92) | 0.200 (p39) / 0.173 (p32) |
| `CMC-V-L3` | `video_0009$_$0011` | -0.289 (p7) | `video_0017$_$0008` (S2_cross_video) | 0.397 → 0.108 | -0.289 (-0.212 ± 0.104) | -1.00 (p43) | 0.116 (p13) / 0.125 (p16) |

## SHF — High / low distribution shift

| Code | Test id | Selection score (pctl) | Candidate (stage; flags) | Error before → after | CMC (5-seed mean ± SD) | Δd₅ (pctl) | WCG gating / attention (pctl) |
|---|---|---|---|---|---|---|---|
| `SHF-T-H1` | `video_0023$_$0007` | +4.885 (p98) | `video_0056$_$0032` (S2_cross_video) | 1.159 → 0.400 | -0.760 (-1.023 ± 0.169) | +4.89 (p98) | 0.214 (p45) / 0.234 (p54) |
| `SHF-T-H2` | `video_0027$_$0008` | +3.726 (p95) | `video_0039$_$0003` (S2_cross_video) | 0.477 → 0.302 | -0.175 (+0.128 ± 0.382) | +3.73 (p95) | 0.239 (p57) / 0.348 (p89) |
| `SHF-T-H3` | `video_0037$_$0017` | +2.588 (p91) | `video_0037$_$0023` (S1_same_video; same video, weak match) | 0.082 → 1.702 | +1.620 (+1.763 ± 0.143) | +2.59 (p91) | 0.336 (p84) / 0.360 (p91) |
| `SHF-T-L1` | `video_0056$_$0080` | -10.185 (p1) | `video_0032$_$0019` (S2_cross_video; weak match, highly reused) | 0.295 → 0.310 | +0.016 (-0.100 ± 0.145) | -10.18 (p1) | 0.117 (p13) / 0.284 (p71) |
| `SHF-T-L2` | `video_0058$_$0004` | -6.526 (p9) | `video_0059$_$0010` (S2_cross_video; weak match, highly reused) | 0.120 → 0.213 | +0.093 (+0.189 ± 0.188) | -6.53 (p9) | 0.138 (p18) / 0.141 (p22) |
| `SHF-T-L3` | `video_0040$_$0025` | -10.574 (p1) | `video_0045$_$0084` (S2_cross_video) | 0.670 → 0.115 | -0.555 (-0.565 ± 0.115) | -10.57 (p1) | 0.356 (p88) / 0.068 (p4) |
| `SHF-A-H1` | `video_0056$_$0063` | +0.952 (p96) | `video_0054$_$0024` (S2_cross_video) | 0.244 → 0.217 | -0.028 (-0.020 ± 0.020) | +0.95 (p96) | 0.164 (p27) / 0.348 (p89) |
| `SHF-A-H2` | `video_0054$_$0106` | +0.686 (p92) | `video_0054$_$0010` (S1_same_video; same video) | 0.145 → 0.201 | +0.056 (+0.053 ± 0.011) | +0.69 (p92) | 0.330 (p82) / 0.263 (p63) |
| `SHF-A-H3` | `video_0022$_$0007` | +0.647 (p91) | `video_0043$_$0045` (S2_cross_video; highly reused) | 0.424 → 0.504 | +0.080 (+0.087 ± 0.031) | +0.65 (p91) | 0.225 (p51) / 0.331 (p84) |
| `SHF-A-L1` | `video_0038$_$0042` | -1.595 (p5) | `video_0054$_$0024` (S2_cross_video) | 0.929 → 0.953 | +0.023 (+0.017 ± 0.018) | -1.60 (p5) | 0.336 (p84) / 0.186 (p38) |
| `SHF-A-L2` | `video_0011$_$0017` | -1.429 (p8) | `video_0054$_$0022` (S2_cross_video; weak match) | 0.000 → 0.000 | +0.000 (+0.000 ± 0.000) | -1.43 (p8) | 0.407 (p96) / 0.261 (p62) |
| `SHF-A-L3` | `video_0039$_$0005` | -2.307 (p2) | `video_0054$_$0022` (S2_cross_video; weak match) | 0.209 → 0.227 | +0.017 (+0.014 ± 0.028) | -2.31 (p2) | 0.189 (p36) / 0.050 (p1) |
| `SHF-V-H1` | `video_0026$_$0020` | +3.809 (p94) | `video_0026$_$0023` (S1_same_video; same video, weak match) | 0.391 → 0.326 | -0.065 (-0.149 ± 0.156) | +3.81 (p94) | 0.144 (p20) / 0.332 (p85) |
| `SHF-V-H2` | `video_0041$_$0031` | +4.964 (p96) | `video_0040$_$0028` (S2_cross_video) | 0.943 → 0.759 | -0.184 (-0.147 ± 0.078) | +4.96 (p96) | 0.178 (p32) / 0.276 (p67) |
| `SHF-V-H3` | `video_0054$_$0037` | +6.660 (p98) | `video_0054$_$0162` (S1_same_video; same video, weak match) | 0.642 → 0.687 | +0.046 (+0.103 ± 0.190) | +6.66 (p98) | 0.226 (p52) / 0.188 (p40) |
| `SHF-V-L1` | `video_0038$_$0009` | -5.717 (p6) | `video_0035$_$0014` (S2_cross_video) | 0.342 → 0.681 | +0.339 (+0.497 ± 0.129) | -5.72 (p6) | 0.138 (p18) / 0.151 (p26) |
| `SHF-V-L2` | `video_0016$_$0033` | -6.004 (p5) | `video_0034$_$0023` (S2_cross_video) | 1.283 → 1.673 | +0.390 (+0.516 ± 0.135) | -6.00 (p5) | 0.053 (p2) / 0.102 (p9) |
| `SHF-V-L3` | `video_0025$_$0013` | -4.684 (p8) | `video_0001$_$0030` (S2_cross_video) | 0.050 → 0.494 | +0.444 (+0.387 ± 0.117) | -4.68 (p8) | 0.397 (p94) / 0.268 (p64) |

## WCG — High / low weight–contribution disagreement

| Code | Test id | WCG (pctl) | w T / A / V | own C T / A / V | Other model's WCG (pctl) | Frozen CMC T / A / V |
|---|---|---|---|---|---|---|
| `WCG-GAT-H1` | `video_0024$_$0082` | 0.404 (p95) | 0.43 / 0.18 / 0.39 | 0.00 / 0.00 / 1.00 | 0.218 (p49) | +0.346 / +0.000 / +1.084 |
| `WCG-GAT-H2` | `video_0047$_$0044` | 0.456 (p99) | 0.24 / 0.24 / 0.52 | 0.92 / 0.05 / 0.03 | 0.382 (p94) | +0.640 / +0.065 / +0.158 |
| `WCG-GAT-H3` | `video_0015$_$0035` | 0.497 (p100) | 0.17 / 0.46 / 0.37 | 0.91 / 0.07 / 0.01 | 0.228 (p52) | +0.808 / -0.078 / -0.369 |
| `WCG-GAT-L1` | `video_0010$_$0037` | 0.047 (p1) | 0.50 / 0.13 / 0.37 | 0.50 / 0.06 / 0.44 | 0.123 (p15) | +0.827 / -0.088 / +0.210 |
| `WCG-GAT-L2` | `video_0003$_$0006` | 0.083 (p6) | 0.39 / 0.18 / 0.44 | 0.48 / 0.05 / 0.47 | 0.215 (p48) | -0.089 / +0.088 / -0.161 |
| `WCG-GAT-L3` | `video_0025$_$0017` | 0.071 (p5) | 0.57 / 0.08 / 0.35 | 0.52 / 0.03 / 0.45 | 0.313 (p80) | -0.614 / +0.047 / -0.634 |
| `WCG-ATT-H1` | `video_0043$_$0026` | 0.375 (p93) | 0.29 / 0.28 / 0.44 | 0.85 / 0.04 / 0.11 | 0.406 (p95) | +1.208 / +0.000 / +0.000 |
| `WCG-ATT-H2` | `video_0022$_$0019` | 0.371 (p92) | 0.20 / 0.46 / 0.34 | 0.76 / 0.10 / 0.14 | 0.361 (p89) | +0.712 / -0.025 / -0.261 |
| `WCG-ATT-H3` | `video_0011$_$0021` | 0.364 (p91) | 0.29 / 0.29 / 0.41 | 0.84 / 0.03 / 0.13 | 0.394 (p94) | +1.032 / -0.057 / -0.341 |
| `WCG-ATT-L1` | `video_0016$_$0016` | 0.075 (p5) | 0.45 / 0.29 / 0.26 | 0.40 / 0.23 / 0.37 | 0.286 (p71) | -0.374 / +0.114 / +0.266 |
| `WCG-ATT-L2` | `video_0046$_$0053` | 0.103 (p10) | 0.29 / 0.30 / 0.42 | 0.29 / 0.14 / 0.57 | 0.246 (p59) | -0.025 / +0.121 / -0.224 |
| `WCG-ATT-L3` | `video_0035$_$0035` | 0.073 (p5) | 0.30 / 0.27 / 0.43 | 0.37 / 0.16 / 0.47 | 0.098 (p8) | -0.123 / -0.016 / -0.125 |

Columns: the selection score and its mid-rank percentile within the stratum's pool; the P14 candidate, its search stage and flags; the frozen primary model's per-row error |clip(ŷ) − clip(y)| on the original and after the replacement (their difference is the CMC), with the 5-seed mean ± SD of the CMC; the per-sample k-NN distance change Δd₅ (negative = the replacement sits closer to the training data than the original did); the row's WCG under the gating and attention models (own CMC).

## Representativeness (descriptive; no test)

Median within-pool percentile of each dimension over the whole tail (or class) and over its 3 drawn units.

| Category | Stratum | Pole | Size | CMC tail / drawn | Δd₅ tail / drawn | WCG gat tail / drawn | WCG att tail / drawn |
|---|---|---|---:|---|---|---|---|
| CMC | Text | high | 46 | 95 / 95 | 72 / 90 | 72 / 85 | 79 / 78 |
| CMC | Text | low | 46 | 5 / 7 | 49 / 45 | 42 / 76 | 42 / 40 |
| CMC | Audio | high | 46 | 95 / 97 | 40 / 6 | 50 / 34 | 53 / 53 |
| CMC | Audio | low | 46 | 5 / 9 | 41 / 24 | 36 / 16 | 35 / 23 |
| CMC | Visual | high | 46 | 95 / 95 | 59 / 64 | 38 / 42 | 37 / 44 |
| CMC | Visual | low | 46 | 5 / 3 | 44 / 89 | 48 / 39 | 40 / 32 |
| SHF | Text | high | 46 | 66 / 17 | 95 / 95 | 67 / 57 | 67 / 89 |
| SHF | Text | low | 46 | 51 / 33 | 5 / 1 | 35 / 18 | 53 / 22 |
| SHF | Audio | high | 46 | 44 / 77 | 95 / 92 | 44 / 51 | 56 / 84 |
| SHF | Audio | low | 46 | 56 / 55 | 5 / 5 | 51 / 84 | 51 / 38 |
| SHF | Visual | high | 46 | 50 / 26 | 95 / 96 | 54 / 32 | 38 / 67 |
| SHF | Visual | low | 46 | 45 / 83 | 5 / 6 | 44 / 18 | 39 / 26 |
| WCG | Gating | high | 46 | per modality | per modality | 95 / 99 | 73 / 52 |
| WCG | Gating | low | 46 | per modality | per modality | 5 / 5 | 29 / 48 |
| WCG | Attention | high | 46 | per modality | per modality | 77 / 94 | 95 / 92 |
| WCG | Attention | low | 46 | per modality | per modality | 38 / 59 | 5 / 5 |

## Overlap

48 examples cover 48 distinct test rows.
- No test row was drawn twice.

## Checks

- 32 per-unit scores reproduce their owner's recorded mean over the 457 rows (max |difference| 5.0e-10, tolerance 1e-09): P16 k-NN shift, P19 CMC, P23 WCG.
- Input checksums asserted: `train_means`, `candidates`, `p19_predictions`, `p18_probes`, `p23_predictions`, `gating_weights`, `attention_weights`; P16's reuse cut-off recomputed from train/valid; P18's probes refitted from training rows equal `leakage_probes.json`.
- The main version's draws are identical to the all-RQ version's draws of the same categories (asserted).

## Files

- `selection.json`: rule, pools, thresholds, seeds, checks, inputs and every selected example with its full profile.
- `selected_examples.csv`: one line per example.
- Figures: `figures/p29_qualitative_analysis/f9_examples_main.png`, `figures/p29_qualitative_analysis/selection_pools_main.png`.
