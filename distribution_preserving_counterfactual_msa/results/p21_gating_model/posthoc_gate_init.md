# P21 — post-hoc diagnostic: trained gate vs its initialisation

**Not pre-registered; descriptive only.** It changes nothing in the model, its selection or the pre-registered summaries in `report.md`. Each seed model's trained weights are compared with the weights of the same seed's untrained model (rebuilt with `set_seed(seed)`, as `train_one` builds it).

## Test (457 rows)

| Seed | Mean abs(w − w_init) | r(w, w_init) T / A / V | Same top modality as init | Entropy init → trained | Per-row SD init → trained (T / A / V) | Gate ‖ΔW‖/‖W_init‖ |
|---:|---|---|---|---|---|---|
| 0 | 0.1349 | 0.307 / 0.259 / -0.005 | 0.440 | 0.920 → 0.921 | 0.127 → 0.127 / 0.140 → 0.141 / 0.150 → 0.146 | 0.396 |
| 1 | 0.1154 | 0.497 / 0.541 / 0.472 | 0.525 | 0.900 → 0.927 | 0.188 → 0.120 / 0.144 → 0.144 / 0.125 → 0.134 | 0.294 |
| 2 | 0.1148 | 0.326 / 0.417 / 0.545 | 0.536 | 0.913 → 0.923 | 0.134 → 0.123 / 0.157 → 0.145 / 0.143 → 0.139 | 0.292 |
| 3 | 0.0997 | 0.406 / 0.642 / 0.626 | 0.571 | 0.928 → 0.918 | 0.129 → 0.126 / 0.147 → 0.139 / 0.119 → 0.153 | 0.224 |
| 4 | 0.1229 | 0.361 / 0.391 / 0.503 | 0.523 | 0.935 → 0.893 | 0.128 → 0.154 / 0.120 → 0.154 / 0.129 → 0.166 | 0.332 |

## Validation (455 rows)

| Seed | Mean abs(w − w_init) | r(w, w_init) T / A / V | Same top modality as init | Entropy init → trained | Per-row SD init → trained (T / A / V) | Gate ‖ΔW‖/‖W_init‖ |
|---:|---|---|---|---|---|---|
| 0 | 0.1366 | 0.287 / 0.277 / -0.102 | 0.455 | 0.907 → 0.922 | 0.137 → 0.126 / 0.142 → 0.133 / 0.171 → 0.143 | 0.396 |
| 1 | 0.1094 | 0.446 / 0.463 / 0.603 | 0.543 | 0.897 → 0.933 | 0.190 → 0.118 / 0.145 → 0.137 / 0.125 → 0.126 | 0.294 |
| 2 | 0.1227 | 0.361 / 0.218 / 0.293 | 0.484 | 0.908 → 0.931 | 0.135 → 0.125 / 0.157 → 0.139 / 0.157 → 0.121 | 0.292 |
| 3 | 0.0973 | 0.479 / 0.720 / 0.678 | 0.589 | 0.920 → 0.912 | 0.130 → 0.125 / 0.157 → 0.147 / 0.129 → 0.158 | 0.224 |
| 4 | 0.1219 | 0.398 / 0.340 / 0.533 | 0.475 | 0.937 → 0.892 | 0.134 → 0.151 / 0.114 → 0.155 / 0.125 → 0.165 | 0.332 |

Modalities: Text, Audio, Visual. Run `posthoc_gate_init_20261103T190054Z_seed0`, commit `88c447eeee3d`.
