# P29 — Qualitative analysis: all-RQ version (RQ1–RQ4)

Run `qualitative_20261109T160303Z_seed0` · commit `f20bcb8581e4` · rule `analysis/QUALITATIVE_SELECTION_SPEC.md`, pre-registered in `7f24c6f` before any example was selected · the other version: [../report.md](../report.md).

## What this is

- **84 examples** of the proposed distribution-preserving replacement on the CH-SIMS test set (457 rows), chosen by a fixed rule, not by whether they support a hypothesis: for each category, stratum and pole, 3 units drawn at random from the top or bottom decile (or from the class, for success), each draw with its own seed.
- Categories: **SUC** Successful / unsuccessful intervention; **CMC** High / low CMC; **SHF** High / low distribution shift; **LEK** High / low cross-modal leakage; **WCG** High / low weight–contribution disagreement.
- The examples **illustrate**; they test nothing and cannot support or refute H1–H4. CMC is a counterfactual contribution estimate and WCG an agreement diagnostic, and the CH-SIMS unimodal labels are semantic supervision (SR4, SR5).
- All-RQ version: adds the success and leakage categories and the RQ2 quantities (target change, drift, leakage) to every example.
- Labels and transcripts are not in the repository. A git-ignored companion (`data/processed/p29_qualitative_analysis/example_content.csv`) has them for a human reader.

## Pools, thresholds and draws

| Category | Stratum | Pool | Pole | Threshold | In pole | Drawn |
|---|---|---:|---|---:|---:|---|
| SUC | Text | 457 | successful | — | 330 | `video_0045$_$0023`, `video_0002$_$0032`, `video_0023$_$0031` |
| SUC | Text | 457 | unsuccessful | — | 127 | `video_0040$_$0041`, `video_0041$_$0031`, `video_0053$_$0049` |
| SUC | Audio | 457 | successful | — | 228 | `video_0047$_$0042`, `video_0043$_$0004`, `video_0047$_$0054` |
| SUC | Audio | 457 | unsuccessful | — | 229 | `video_0023$_$0035`, `video_0023$_$0002`, `video_0058$_$0002` |
| SUC | Visual | 457 | successful | — | 328 | `video_0023$_$0002`, `video_0009$_$0003`, `video_0011$_$0010` |
| SUC | Visual | 457 | unsuccessful | — | 129 | `video_0041$_$0017`, `video_0046$_$0034`, `video_0001$_$0031` |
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
| LEK | Text | 457 | high | 0.7176 | 46 | `video_0030$_$0042`, `video_0042$_$0018`, `video_0037$_$0015` |
| LEK | Text | 457 | low | 0.0877 | 46 | `video_0025$_$0033`, `video_0002$_$0032`, `video_0033$_$0010` |
| LEK | Audio | 457 | high | 0.1648 | 46 | `video_0043$_$0043`, `video_0010$_$0007`, `video_0053$_$0060` |
| LEK | Audio | 457 | low | 0.0172 | 46 | `video_0040$_$0051`, `video_0023$_$0010`, `video_0053$_$0037` |
| LEK | Visual | 457 | high | 0.4991 | 46 | `video_0025$_$0014`, `video_0021$_$0005`, `video_0027$_$0035` |
| LEK | Visual | 457 | low | 0.0523 | 46 | `video_0053$_$0007`, `video_0047$_$0016`, `video_0040$_$0025` |
| WCG | Gating | 457 | high | 0.3627 | 46 | `video_0024$_$0082`, `video_0047$_$0044`, `video_0015$_$0035` |
| WCG | Gating | 457 | low | 0.1076 | 46 | `video_0010$_$0037`, `video_0003$_$0006`, `video_0025$_$0017` |
| WCG | Attention | 457 | high | 0.3536 | 46 | `video_0043$_$0026`, `video_0022$_$0019`, `video_0011$_$0021` |
| WCG | Attention | 457 | low | 0.1030 | 46 | `video_0016$_$0016`, `video_0046$_$0053`, `video_0035$_$0035` |

## SUC — Successful / unsuccessful intervention

| Code | Test id | Selection score (pctl) | Candidate (stage; flags) | Error before → after | CMC (5-seed mean ± SD) | Δd₅ (pctl) | WCG gating / attention (pctl) | Target change / drifts | Semantic outcome | Leakage mean (pctl) |
|---|---|---|---|---|---|---|---|---|---|---|
| `SUC-T-S1` | `video_0045$_$0023` | successful | `video_0045$_$0017` (S1_same_video; same video) | 0.590 → 0.887 | +0.297 (+0.084 ± 0.206) | -2.74 (p38) | 0.317 (p79) / 0.299 (p77) | 1.6 / A 0.2, V 0.2 | successful | 0.244 (p42) |
| `SUC-T-S2` | `video_0002$_$0032` | successful | `video_0017$_$0017` (S2_cross_video) | 0.239 → 0.106 | -0.134 (-0.035 ± 0.100) | -1.39 (p52) | 0.167 (p29) / 0.123 (p15) | 1.4 / A 0.4, V 0.6 | successful | 0.084 (p10) |
| `SUC-T-S3` | `video_0023$_$0031` | successful | `video_0030$_$0026` (S2_cross_video) | 0.044 → 1.002 | +0.957 (+0.680 ± 0.181) | +0.60 (p75) | 0.177 (p32) / 0.322 (p83) | 1.2 / A 1.0, V 1.0 | successful | 0.029 (p2) |
| `SUC-T-U1` | `video_0040$_$0041` | unsuccessful | `video_0040$_$0005` (S1_same_video; same video) | 0.663 → 0.761 | +0.098 (-0.045 ± 0.124) | +4.62 (p97) | 0.191 (p37) / 0.127 (p17) | 0.0 / A 0.6, V 0.4 | both | 0.049 (p4) |
| `SUC-T-U2` | `video_0041$_$0031` | unsuccessful | `video_0043$_$0060` (S2_cross_video) | 0.943 → 1.226 | +0.284 (+0.281 ± 0.082) | -8.11 (p3) | 0.178 (p32) / 0.276 (p67) | 0.8 / A 1.0, V 1.0 | drift >= target change | 0.278 (p47) |
| `SUC-T-U3` | `video_0053$_$0049` | unsuccessful | `video_0017$_$0017` (S2_cross_video) | 0.819 → 1.114 | +0.295 (+0.285 ± 0.232) | -3.98 (p25) | 0.052 (p2) / 0.181 (p35) | 1.2 / A 0.6, V 1.2 | drift >= target change | 0.452 (p70) |
| `SUC-A-S1` | `video_0047$_$0042` | successful | `video_0054$_$0114` (S2_cross_video; weak match) | 0.418 → 0.417 | -0.001 (+0.009 ± 0.013) | +0.34 (p77) | 0.233 (p55) / 0.158 (p28) | 1.4 / T 0.4, V 0.4 | successful | 0.024 (p16) |
| `SUC-A-S2` | `video_0043$_$0004` | successful | `video_0043$_$0045` (S1_same_video; same video, highly reused) | 0.153 → 0.204 | +0.051 (+0.027 ± 0.027) | -0.16 (p46) | 0.095 (p8) / 0.066 (p4) | 0.8 / T 0.2, V 0.4 | successful | 0.196 (p95) |
| `SUC-A-S3` | `video_0047$_$0054` | successful | `video_0043$_$0045` (S2_cross_video; highly reused) | 0.183 → 0.205 | +0.022 (+0.028 ± 0.019) | -0.05 (p52) | 0.164 (p27) / 0.210 (p46) | 0.8 / T 0.2, V 0.4 | successful | 0.080 (p59) |
| `SUC-A-U1` | `video_0023$_$0035` | unsuccessful | `video_0060$_$0028` (S2_cross_video) | 0.000 → 0.000 | +0.000 (-0.017 ± 0.019) | +1.28 (p99) | 0.146 (p21) / 0.133 (p19) | 0.0 / T 0.2, V 0.8 | both | 0.062 (p47) |
| `SUC-A-U2` | `video_0023$_$0002` | unsuccessful | `video_0023$_$0017` (S1_same_video; same video) | 0.377 → 0.284 | -0.094 (-0.069 ± 0.016) | -0.07 (p51) | 0.126 (p15) / 0.123 (p15) | 0.4 / T 0.4, V 0.6 | both | 0.058 (p44) |
| `SUC-A-U3` | `video_0058$_$0002` | unsuccessful | `video_0046$_$0008` (S2_cross_video) | 0.219 → 0.258 | +0.039 (+0.053 ± 0.022) | +0.19 (p71) | 0.118 (p13) / 0.333 (p86) | 0.8 / T 0.8, V 0.6 | drift >= target change | 0.113 (p78) |
| `SUC-V-S1` | `video_0023$_$0002` | successful | `video_0023$_$0001` (S1_same_video; same video) | 0.377 → 0.515 | +0.138 (-0.032 ± 0.147) | +2.14 (p87) | 0.126 (p15) / 0.123 (p15) | 1.6 / T 0.8, A 0.4 | successful | 0.055 (p11) |
| `SUC-V-S2` | `video_0009$_$0003` | successful | `video_0024$_$0038` (S2_cross_video) | 0.168 → 0.564 | +0.396 (+0.412 ± 0.064) | -0.05 (p58) | 0.297 (p75) / 0.287 (p72) | 2.0 / T 0.0, A 0.4 | successful | 0.278 (p64) |
| `SUC-V-S3` | `video_0011$_$0010` | successful | `video_0054$_$0144` (S2_cross_video) | 0.419 → 0.468 | +0.049 (+0.104 ± 0.134) | -2.43 (p24) | 0.394 (p94) / 0.057 (p2) | 1.0 / T 0.6, A 0.8 | successful | 0.028 (p2) |
| `SUC-V-U1` | `video_0041$_$0017` | unsuccessful | `video_0052$_$0022` (S2_cross_video) | 1.096 → 0.835 | -0.262 (-0.264 ± 0.104) | -0.18 (p55) | 0.302 (p76) / 0.217 (p48) | 0.6 / T 0.2, A 0.6 | both | 0.239 (p56) |
| `SUC-V-U2` | `video_0046$_$0034` | unsuccessful | `video_0023$_$0023` (S2_cross_video) | 0.413 → 0.013 | -0.401 (-0.365 ± 0.131) | +3.74 (p94) | 0.217 (p47) / 0.155 (p27) | 0.8 / T 0.8, A 1.0 | both | 0.405 (p80) |
| `SUC-V-U3` | `video_0001$_$0031` | unsuccessful | `video_0001$_$0013` (S1_same_video; same video, weak match) | 1.468 → 1.157 | -0.311 (-0.418 ± 0.117) | -1.48 (p36) | 0.226 (p51) / 0.278 (p68) | 0.4 / T 0.0, A 0.6 | both | 0.199 (p47) |

## CMC — High / low CMC

| Code | Test id | Selection score (pctl) | Candidate (stage; flags) | Error before → after | CMC (5-seed mean ± SD) | Δd₅ (pctl) | WCG gating / attention (pctl) | Target change / drifts | Semantic outcome | Leakage mean (pctl) |
|---|---|---|---|---|---|---|---|---|---|---|
| `CMC-T-H1` | `video_0038$_$0032` | +1.077 (p93) | `video_0038$_$0017` (S1_same_video; same video) | 0.084 → 1.161 | +1.077 (+0.901 ± 0.211) | +2.20 (p90) | 0.470 (p99) / 0.385 (p95) | 2.0 / A 0.4, V 0.4 | successful | 0.637 (p85) |
| `CMC-T-H2` | `video_0038$_$0020` | +1.118 (p95) | `video_0038$_$0013` (S1_same_video; same video, weak match) | 0.000 → 1.118 | +1.118 (+1.274 ± 0.137) | -2.89 (p36) | 0.222 (p50) / 0.307 (p78) | 0.6 / A 1.0, V 1.0 | drift >= target change | 0.916 (p98) |
| `CMC-T-H3` | `video_0055$_$0030` | +1.237 (p97) | `video_0055$_$0029` (S1_same_video; same video, weak match) | 0.040 → 1.277 | +1.237 (+1.022 ± 0.205) | +4.28 (p96) | 0.338 (p85) / 0.306 (p78) | 1.8 / A 0.4, V 0.2 | successful | 0.896 (p98) |
| `CMC-T-L1` | `video_0048$_$0022` | -0.841 (p2) | `video_0046$_$0016` (S2_cross_video) | 1.182 → 0.341 | -0.841 (-0.938 ± 0.218) | +1.18 (p82) | 0.123 (p14) / 0.189 (p40) | 1.6 / A 1.0, V 0.4 | successful | 0.545 (p80) |
| `CMC-T-L2` | `video_0045$_$0047` | -0.448 (p8) | `video_0045$_$0067` (S1_same_video; same video) | 0.508 → 0.061 | -0.448 (-0.407 ± 0.191) | -2.63 (p38) | 0.346 (p85) / 0.103 (p10) | 1.0 / A 0.2, V 0.2 | successful | 0.272 (p46) |
| `CMC-T-L3` | `video_0041$_$0017` | -0.519 (p7) | `video_0047$_$0006` (S2_cross_video; weak match) | 1.096 → 0.577 | -0.519 (-0.436 ± 0.145) | -1.96 (p45) | 0.302 (p76) / 0.217 (p48) | 0.2 / A 0.6, V 1.0 | both | 0.134 (p21) |
| `CMC-A-H1` | `video_0054$_$0137` | +0.114 (p92) | `video_0054$_$0084` (S1_same_video; same video) | 0.188 → 0.302 | +0.114 (+0.117 ± 0.020) | -1.53 (p6) | 0.182 (p34) / 0.356 (p90) | 0.2 / T 0.0, V 0.4 | both | 0.062 (p47) |
| `CMC-A-H2` | `video_0006$_$0015` | +0.158 (p97) | `video_0023$_$0054` (S2_cross_video) | 0.000 → 0.158 | +0.158 (+0.136 ± 0.087) | -0.14 (p47) | 0.049 (p1) / 0.115 (p13) | 1.4 / T 0.2, V 0.6 | successful | 0.179 (p93) |
| `CMC-A-H3` | `video_0024$_$0091` | +0.223 (p99) | `video_0024$_$0099` (S1_same_video; same video, weak match) | 0.832 → 1.055 | +0.223 (+0.245 ± 0.031) | -2.15 (p3) | 0.180 (p34) / 0.229 (p53) | 0.4 / T 0.2, V 0.6 | drift >= target change | 0.072 (p54) |
| `CMC-A-L1` | `video_0011$_$0020` | -0.082 (p9) | `video_0043$_$0045` (S2_cross_video; highly reused) | 0.462 → 0.381 | -0.082 (-0.077 ± 0.009) | -1.04 (p15) | 0.348 (p85) / 0.143 (p23) | 1.0 / T 0.4, V 0.4 | successful | 0.097 (p70) |
| `CMC-A-L2` | `video_0056$_$0060` | -0.080 (p10) | `video_0038$_$0014` (S2_cross_video) | 0.193 → 0.113 | -0.080 (-0.029 ± 0.043) | +0.86 (p94) | 0.057 (p2) / 0.208 (p45) | 0.8 / T 0.4, V 0.8 | drift >= target change | 0.046 (p38) |
| `CMC-A-L3` | `video_0025$_$0053` | -0.090 (p7) | `video_0054$_$0024` (S2_cross_video) | 0.374 → 0.285 | -0.090 (-0.059 ± 0.019) | -0.65 (p24) | 0.135 (p16) / 0.066 (p4) | 0.8 / T 0.6, V 0.6 | successful | 0.219 (p96) |
| `CMC-V-H1` | `video_0054$_$0040` | +0.626 (p95) | `video_0054$_$0177` (S1_same_video; same video, highly reused) | 0.963 → 1.589 | +0.626 (+0.638 ± 0.187) | +1.17 (p76) | 0.205 (p42) / 0.091 (p7) | 1.6 / T 0.2, A 0.6 | successful | 0.583 (p93) |
| `CMC-V-H2` | `video_0051$_$0038` | +0.664 (p97) | `video_0024$_$0034` (S2_cross_video) | 0.187 → 0.851 | +0.664 (+0.675 ± 0.093) | +0.29 (p64) | 0.135 (p17) / 0.205 (p44) | 1.4 / T 0.4, A 0.8 | successful | 0.585 (p93) |
| `CMC-V-H3` | `video_0050$_$0010` | +0.615 (p94) | `video_0050$_$0012` (S1_same_video; same video, weak match) | 0.601 → 1.216 | +0.615 (+0.532 ± 0.057) | +0.21 (p62) | 0.352 (p87) / 0.277 (p68) | 1.8 / T 0.8, A 1.0 | successful | 0.285 (p65) |
| `CMC-V-L1` | `video_0045$_$0089` | -0.471 (p2) | `video_0045$_$0010` (S1_same_video; same video, weak match) | 0.530 → 0.059 | -0.471 (-0.167 ± 0.292) | +2.55 (p89) | 0.371 (p91) / 0.297 (p76) | 0.2 / T 0.6, A 0.2 | both | 0.225 (p52) |
| `CMC-V-L2` | `video_0053$_$0038` | -0.449 (p3) | `video_0053$_$0020` (S1_same_video; same video, weak match) | 0.682 → 0.233 | -0.449 (-0.408 ± 0.092) | +3.45 (p92) | 0.200 (p39) / 0.173 (p32) | 1.4 / T 0.4, A 0.6 | successful | 0.443 (p85) |
| `CMC-V-L3` | `video_0009$_$0011` | -0.289 (p7) | `video_0017$_$0008` (S2_cross_video) | 0.397 → 0.108 | -0.289 (-0.212 ± 0.104) | -1.00 (p43) | 0.116 (p13) / 0.125 (p16) | 0.6 / T 0.2, A 0.6 | drift >= target change | 0.174 (p40) |

## SHF — High / low distribution shift

| Code | Test id | Selection score (pctl) | Candidate (stage; flags) | Error before → after | CMC (5-seed mean ± SD) | Δd₅ (pctl) | WCG gating / attention (pctl) | Target change / drifts | Semantic outcome | Leakage mean (pctl) |
|---|---|---|---|---|---|---|---|---|---|---|
| `SHF-T-H1` | `video_0023$_$0007` | +4.885 (p98) | `video_0056$_$0032` (S2_cross_video) | 1.159 → 0.400 | -0.760 (-1.023 ± 0.169) | +4.89 (p98) | 0.214 (p45) / 0.234 (p54) | 0.4 / A 0.2, V 0.0 | no flip | 0.662 (p87) |
| `SHF-T-H2` | `video_0027$_$0008` | +3.726 (p95) | `video_0039$_$0003` (S2_cross_video) | 0.477 → 0.302 | -0.175 (+0.128 ± 0.382) | +3.73 (p95) | 0.239 (p57) / 0.348 (p89) | 0.2 / A 0.4, V 0.4 | both | 0.495 (p74) |
| `SHF-T-H3` | `video_0037$_$0017` | +2.588 (p91) | `video_0037$_$0023` (S1_same_video; same video, weak match) | 0.082 → 1.702 | +1.620 (+1.763 ± 0.143) | +2.59 (p91) | 0.336 (p84) / 0.360 (p91) | 1.4 / A 0.8, V 0.4 | successful | 0.888 (p97) |
| `SHF-T-L1` | `video_0056$_$0080` | -10.185 (p1) | `video_0032$_$0019` (S2_cross_video; weak match, highly reused) | 0.295 → 0.310 | +0.016 (-0.100 ± 0.145) | -10.18 (p1) | 0.117 (p13) / 0.284 (p71) | 0.6 / A 0.0, V 0.0 | successful | 0.131 (p20) |
| `SHF-T-L2` | `video_0058$_$0004` | -6.526 (p9) | `video_0059$_$0010` (S2_cross_video; weak match, highly reused) | 0.120 → 0.213 | +0.093 (+0.189 ± 0.188) | -6.53 (p9) | 0.138 (p18) / 0.141 (p22) | 1.6 / A 0.2, V 0.2 | successful | 0.271 (p45) |
| `SHF-T-L3` | `video_0040$_$0025` | -10.574 (p1) | `video_0045$_$0084` (S2_cross_video) | 0.670 → 0.115 | -0.555 (-0.565 ± 0.115) | -10.57 (p1) | 0.356 (p88) / 0.068 (p4) | 0.4 / A 0.0, V 0.0 | successful | 0.274 (p47) |
| `SHF-A-H1` | `video_0056$_$0063` | +0.952 (p96) | `video_0054$_$0024` (S2_cross_video) | 0.244 → 0.217 | -0.028 (-0.020 ± 0.020) | +0.95 (p96) | 0.164 (p27) / 0.348 (p89) | 0.6 / T 0.2, V 0.2 | successful | 0.113 (p77) |
| `SHF-A-H2` | `video_0054$_$0106` | +0.686 (p92) | `video_0054$_$0010` (S1_same_video; same video) | 0.145 → 0.201 | +0.056 (+0.053 ± 0.011) | +0.69 (p92) | 0.330 (p82) / 0.263 (p63) | 1.6 / T 0.2, V 1.0 | successful | 0.023 (p15) |
| `SHF-A-H3` | `video_0022$_$0007` | +0.647 (p91) | `video_0043$_$0045` (S2_cross_video; highly reused) | 0.424 → 0.504 | +0.080 (+0.087 ± 0.031) | +0.65 (p91) | 0.225 (p51) / 0.331 (p84) | 1.8 / T 0.8, V 0.6 | successful | 0.083 (p61) |
| `SHF-A-L1` | `video_0038$_$0042` | -1.595 (p5) | `video_0054$_$0024` (S2_cross_video) | 0.929 → 0.953 | +0.023 (+0.017 ± 0.018) | -1.60 (p5) | 0.336 (p84) / 0.186 (p38) | 1.4 / T 0.6, V 1.0 | successful | 0.116 (p79) |
| `SHF-A-L2` | `video_0011$_$0017` | -1.429 (p8) | `video_0054$_$0022` (S2_cross_video; weak match) | 0.000 → 0.000 | +0.000 (+0.000 ± 0.000) | -1.43 (p8) | 0.407 (p96) / 0.261 (p62) | 1.4 / T 0.2, V 0.6 | successful | 0.028 (p19) |
| `SHF-A-L3` | `video_0039$_$0005` | -2.307 (p2) | `video_0054$_$0022` (S2_cross_video; weak match) | 0.209 → 0.227 | +0.017 (+0.014 ± 0.028) | -2.31 (p2) | 0.189 (p36) / 0.050 (p1) | 1.0 / T 0.6, V 0.6 | successful | 0.078 (p58) |
| `SHF-V-H1` | `video_0026$_$0020` | +3.809 (p94) | `video_0026$_$0023` (S1_same_video; same video, weak match) | 0.391 → 0.326 | -0.065 (-0.149 ± 0.156) | +3.81 (p94) | 0.144 (p20) / 0.332 (p85) | 1.0 / T 0.2, A 1.2 | drift >= target change | 0.167 (p39) |
| `SHF-V-H2` | `video_0041$_$0031` | +4.964 (p96) | `video_0040$_$0028` (S2_cross_video) | 0.943 → 0.759 | -0.184 (-0.147 ± 0.078) | +4.96 (p96) | 0.178 (p32) / 0.276 (p67) | 0.2 / T 0.0, A 1.0 | both | 0.083 (p19) |
| `SHF-V-H3` | `video_0054$_$0037` | +6.660 (p98) | `video_0054$_$0162` (S1_same_video; same video, weak match) | 0.642 → 0.687 | +0.046 (+0.103 ± 0.190) | +6.66 (p98) | 0.226 (p52) / 0.188 (p40) | 1.6 / T 0.4, A 0.6 | successful | 0.035 (p4) |
| `SHF-V-L1` | `video_0038$_$0009` | -5.717 (p6) | `video_0035$_$0014` (S2_cross_video) | 0.342 → 0.681 | +0.339 (+0.497 ± 0.129) | -5.72 (p6) | 0.138 (p18) / 0.151 (p26) | 1.4 / T 0.8, A 1.4 | drift >= target change | 0.126 (p31) |
| `SHF-V-L2` | `video_0016$_$0033` | -6.004 (p5) | `video_0034$_$0023` (S2_cross_video) | 1.283 → 1.673 | +0.390 (+0.516 ± 0.135) | -6.00 (p5) | 0.053 (p2) / 0.102 (p9) | 1.4 / T 1.0, A 1.2 | successful | 0.298 (p69) |
| `SHF-V-L3` | `video_0025$_$0013` | -4.684 (p8) | `video_0001$_$0030` (S2_cross_video) | 0.050 → 0.494 | +0.444 (+0.387 ± 0.117) | -4.68 (p8) | 0.397 (p94) / 0.268 (p64) | 1.4 / T 0.6, A 0.2 | successful | 0.332 (p73) |

## LEK — High / low cross-modal leakage

| Code | Test id | Selection score (pctl) | Candidate (stage; flags) | Error before → after | CMC (5-seed mean ± SD) | Δd₅ (pctl) | WCG gating / attention (pctl) | Target change / drifts | Semantic outcome | Leakage mean (pctl) |
|---|---|---|---|---|---|---|---|---|---|---|
| `LEK-T-H1` | `video_0030$_$0042` | 0.750 (p92) | `video_0024$_$0047` (S2_cross_video) | 0.293 → 0.400 | +0.107 (+0.097 ± 0.095) | +1.03 (p80) | 0.136 (p17) / 0.309 (p78) | 0.2 / A 1.0, V 0.0 | both | 0.750 (p92) |
| `LEK-T-H2` | `video_0042$_$0018` | 0.771 (p93) | `video_0040$_$0034` (S2_cross_video) | 0.474 → 1.372 | +0.898 (+0.953 ± 0.055) | -3.34 (p31) | 0.323 (p80) / 0.298 (p76) | 1.0 / A 0.6, V 1.6 | drift >= target change | 0.771 (p93) |
| `LEK-T-H3` | `video_0037$_$0015` | 1.132 (p100) | `video_0037$_$0023` (S1_same_video; same video, weak match) | 0.000 → 1.527 | +1.527 (+1.577 ± 0.240) | -0.58 (p61) | 0.356 (p88) / 0.419 (p99) | 1.0 / A 0.6, V 0.4 | successful | 1.132 (p100) |
| `LEK-T-L1` | `video_0025$_$0033` | 0.088 (p10) | `video_0023$_$0001` (S2_cross_video) | 0.493 → 0.539 | +0.046 (+0.101 ± 0.125) | -0.75 (p60) | 0.264 (p65) / 0.234 (p54) | 1.6 / A 1.2, V 0.4 | successful | 0.088 (p10) |
| `LEK-T-L2` | `video_0002$_$0032` | 0.084 (p10) | `video_0017$_$0017` (S2_cross_video) | 0.239 → 0.106 | -0.134 (-0.035 ± 0.100) | -1.39 (p52) | 0.167 (p29) / 0.123 (p15) | 1.4 / A 0.4, V 0.6 | successful | 0.084 (p10) |
| `LEK-T-L3` | `video_0033$_$0010` | 0.067 (p6) | `video_0059$_$0010` (S2_cross_video; highly reused) | 0.305 → 0.353 | +0.048 (-0.191 ± 0.178) | +0.07 (p69) | 0.156 (p24) / 0.090 (p6) | 0.6 / A 0.2, V 0.2 | successful | 0.067 (p6) |
| `LEK-A-H1` | `video_0043$_$0043` | 0.169 (p91) | `video_0042$_$0003` (S2_cross_video) | 0.442 → 0.404 | -0.038 (-0.031 ± 0.021) | -0.20 (p44) | 0.213 (p45) / 0.313 (p80) | 0.6 / T 0.4, V 0.0 | successful | 0.169 (p91) |
| `LEK-A-H2` | `video_0010$_$0007` | 0.189 (p94) | `video_0023$_$0054` (S2_cross_video) | 0.000 → 0.167 | +0.167 (+0.065 ± 0.089) | -0.77 (p20) | 0.343 (p85) / 0.347 (p88) | 1.4 / T 0.2, V 0.6 | successful | 0.189 (p94) |
| `LEK-A-H3` | `video_0053$_$0060` | 0.195 (p95) | `video_0054$_$0024` (S2_cross_video; weak match) | 0.093 → 0.132 | +0.038 (-0.043 ± 0.067) | -2.32 (p1) | 0.334 (p83) / 0.273 (p66) | 1.4 / T 0.6, V 0.4 | successful | 0.195 (p95) |
| `LEK-A-L1` | `video_0040$_$0051` | 0.005 (p1) | `video_0043$_$0045` (S2_cross_video; highly reused) | 0.295 → 0.250 | -0.045 (-0.003 ± 0.026) | +0.01 (p57) | 0.192 (p37) / 0.184 (p36) | 1.6 / T 0.8, V 0.2 | successful | 0.005 (p1) |
| `LEK-A-L2` | `video_0023$_$0010` | 0.016 (p9) | `video_0023$_$0006` (S3_same_video_no_nontarget_match; same video) | 0.045 → 0.000 | -0.045 (-0.069 ± 0.029) | -0.45 (p33) | 0.172 (p30) / 0.184 (p37) | 0.6 / T 0.0, V 0.0 | no flip | 0.016 (p9) |
| `LEK-A-L3` | `video_0053$_$0037` | 0.011 (p4) | `video_0054$_$0022` (S2_cross_video) | 0.382 → 0.343 | -0.039 (-0.043 ± 0.014) | +0.16 (p68) | 0.214 (p46) / 0.338 (p87) | 1.0 / T 0.4, V 0.0 | successful | 0.011 (p4) |
| `LEK-V-H1` | `video_0025$_$0014` | 0.502 (p90) | `video_0025$_$0052` (S1_same_video; same video) | 1.253 → 0.535 | -0.718 (-0.784 ± 0.121) | +0.94 (p73) | 0.255 (p63) / 0.234 (p54) | 0.2 / T 0.4, A 0.4 | both | 0.502 (p90) |
| `LEK-V-H2` | `video_0021$_$0005` | 0.577 (p93) | `video_0047$_$0001` (S2_cross_video) | 0.245 → 1.108 | +0.863 (+0.902 ± 0.080) | +2.63 (p90) | 0.411 (p96) / 0.238 (p56) | 0.8 / T 0.2, A 0.4 | successful | 0.577 (p93) |
| `LEK-V-H3` | `video_0027$_$0035` | 0.522 (p92) | `video_0023$_$0023` (S2_cross_video) | 0.000 → 0.501 | +0.501 (+0.506 ± 0.030) | +0.12 (p61) | 0.122 (p14) / 0.143 (p23) | 2.0 / T 0.6, A 0.8 | successful | 0.522 (p92) |
| `LEK-V-L1` | `video_0053$_$0007` | 0.031 (p3) | `video_0053$_$0059` (S1_same_video; same video) | 0.588 → 0.543 | -0.045 (+0.049 ± 0.104) | -2.62 (p21) | 0.232 (p54) / 0.207 (p44) | 1.2 / T 0.2, A 0.4 | successful | 0.031 (p3) |
| `LEK-V-L2` | `video_0047$_$0016` | 0.027 (p2) | `video_0038$_$0046` (S2_cross_video) | 0.034 → 0.005 | -0.028 (-0.035 ± 0.006) | -0.15 (p56) | 0.382 (p93) / 0.404 (p97) | 0.4 / T 0.2, A 0.2 | successful | 0.027 (p2) |
| `LEK-V-L3` | `video_0040$_$0025` | 0.024 (p2) | `video_0040$_$0040` (S1_same_video; same video) | 0.670 → 1.000 | +0.330 (+0.226 ± 0.083) | -1.64 (p33) | 0.356 (p88) / 0.068 (p4) | 1.0 / T 0.0, A 0.6 | successful | 0.024 (p2) |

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

Columns: the selection score and its mid-rank percentile within the stratum's pool; the P14 candidate, its search stage and flags; the frozen primary model's per-row error |clip(ŷ) − clip(y)| on the original and after the replacement (their difference is the CMC), with the 5-seed mean ± SD of the CMC; the per-sample k-NN distance change Δd₅ (negative = the replacement sits closer to the training data than the original did); the row's WCG under the gating and attention models (own CMC); target change and drift in label units (CH-SIMS unimodal labels); the semantic outcome; the mean leakage over the two non-target probes.

## Representativeness (descriptive; no test)

Median within-pool percentile of each dimension over the whole tail (or class) and over its 3 drawn units.

| Category | Stratum | Pole | Size | CMC tail / drawn | Δd₅ tail / drawn | leakage tail / drawn | WCG gat tail / drawn | WCG att tail / drawn | successful tail / drawn |
|---|---|---|---:|---|---|---|---|---|---|
| SUC | Text | successful | 330 | 56 / 56 | 53 / 52 | 53 / 10 | 53 / 32 | 53 / 77 | 1.00 / 1.00 |
| SUC | Text | unsuccessful | 127 | 37 / 55 | 45 / 25 | 46 / 47 | 41 / 32 | 41 / 35 | 0.00 / 0.00 |
| SUC | Audio | successful | 228 | 57 / 60 | 46 / 52 | 54 / 59 | 53 / 27 | 51 / 28 | 1.00 / 1.00 |
| SUC | Audio | unsuccessful | 229 | 44 / 44 | 54 / 71 | 48 / 47 | 46 / 15 | 49 / 19 | 0.00 / 0.00 |
| SUC | Visual | successful | 328 | 58 / 59 | 53 / 58 | 55 / 11 | 49 / 75 | 48 / 15 | 1.00 / 1.00 |
| SUC | Visual | unsuccessful | 129 | 34 / 6 | 43 / 55 | 39 / 56 | 51 / 51 | 57 / 48 | 0.00 / 0.00 |
| CMC | Text | high | 46 | 95 / 95 | 72 / 90 | 86 / 98 | 72 / 85 | 79 / 78 | 0.91 / 0.67 |
| CMC | Text | low | 46 | 5 / 7 | 49 / 45 | 46 / 46 | 42 / 76 | 42 / 40 | 0.61 / 0.67 |
| CMC | Audio | high | 46 | 95 / 97 | 40 / 6 | 65 / 54 | 50 / 34 | 53 / 53 | 0.70 / 0.33 |
| CMC | Audio | low | 46 | 5 / 9 | 41 / 24 | 61 / 70 | 36 / 16 | 35 / 23 | 0.39 / 0.67 |
| CMC | Visual | high | 46 | 95 / 95 | 59 / 64 | 88 / 93 | 38 / 42 | 37 / 44 | 0.87 / 1.00 |
| CMC | Visual | low | 46 | 5 / 3 | 44 / 89 | 63 / 52 | 48 / 39 | 40 / 32 | 0.46 / 0.33 |
| SHF | Text | high | 46 | 66 / 17 | 95 / 95 | 63 / 87 | 67 / 57 | 67 / 89 | 0.67 / 0.33 |
| SHF | Text | low | 46 | 51 / 33 | 5 / 1 | 50 / 45 | 35 / 18 | 53 / 22 | 0.63 / 1.00 |
| SHF | Audio | high | 46 | 44 / 77 | 95 / 92 | 43 / 61 | 44 / 51 | 56 / 84 | 0.46 / 1.00 |
| SHF | Audio | low | 46 | 56 / 55 | 5 / 5 | 68 / 58 | 51 / 84 | 51 / 38 | 0.61 / 1.00 |
| SHF | Visual | high | 46 | 50 / 26 | 95 / 96 | 44 / 19 | 54 / 32 | 38 / 67 | 0.74 / 0.33 |
| SHF | Visual | low | 46 | 45 / 83 | 5 / 6 | 48 / 69 | 44 / 18 | 39 / 26 | 0.67 / 0.67 |
| LEK | Text | high | 46 | 86 / 89 | 51 / 61 | 95 / 93 | 73 / 80 | 77 / 78 | 0.65 / 0.33 |
| LEK | Text | low | 46 | 30 / 35 | 52 / 60 | 5 / 10 | 33 / 29 | 43 / 15 | 0.65 / 1.00 |
| LEK | Audio | high | 46 | 64 / 69 | 29 / 20 | 95 / 94 | 50 / 83 | 36 / 80 | 0.67 / 1.00 |
| LEK | Audio | low | 46 | 56 / 19 | 57 / 57 | 5 / 4 | 47 / 37 | 55 / 37 | 0.48 / 0.67 |
| LEK | Visual | high | 46 | 86 / 89 | 55 / 73 | 95 / 92 | 48 / 63 | 38 / 54 | 0.87 / 0.67 |
| LEK | Visual | low | 46 | 39 / 31 | 46 / 33 | 5 / 2 | 59 / 88 | 69 / 44 | 0.67 / 1.00 |
| WCG | Gating | high | 46 | per modality | per modality | per modality | 95 / 99 | 73 / 52 | — |
| WCG | Gating | low | 46 | per modality | per modality | per modality | 5 / 5 | 29 / 48 | — |
| WCG | Attention | high | 46 | per modality | per modality | per modality | 77 / 94 | 95 / 92 | — |
| WCG | Attention | low | 46 | per modality | per modality | per modality | 38 / 59 | 5 / 5 | — |

## Overlap

84 examples cover 79 distinct test rows.
- `video_0002$_$0032`: SUC-T-S2, LEK-T-L2
- `video_0023$_$0002`: SUC-A-U2, SUC-V-S1
- `video_0040$_$0025`: SHF-T-L3, LEK-V-L3
- `video_0041$_$0017`: SUC-V-U1, CMC-T-L3
- `video_0041$_$0031`: SUC-T-U2, SHF-V-H2

## Checks

- 86 per-unit scores reproduce their owner's recorded mean over the 457 rows (max |difference| 5.0e-10, tolerance 1e-09): P16 k-NN shift, P19 CMC, P23 WCG, P17 target change, drift and flip rate, P18 leakage.
- Input checksums asserted: `train_means`, `candidates`, `p19_predictions`, `p18_probes`, `p23_predictions`, `gating_weights`, `attention_weights`; P16's reuse cut-off recomputed from train/valid; P18's probes refitted from training rows equal `leakage_probes.json`.
- The main version's draws are identical to the all-RQ version's draws of the same categories (asserted).
- Implementation note: C1 compares the target change with each drift on the 0.2 label grid (tolerance analysis.qualitative.LABEL_TOL = 1e-9); the trial runs compared raw floats and counted 11 units with equal label differences as successful (spec, implementation note).

## Files

- `selection.json`: rule, pools, thresholds, seeds, checks, inputs and every selected example with its full profile.
- `selected_examples.csv`: one line per example.
- Figures: `figures/p29_qualitative_analysis/f9_examples_all_rq.png`, `figures/p29_qualitative_analysis/selection_pools_all_rq.png`.
