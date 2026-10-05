# P02 — Verify modality alignment: alignment report

Pre-registered criteria: `analysis/GATE_CRITERIA.md` (SR1, commit `daee976`). Run `logs/p02_verify_alignment/alignment_20261001T172538Z_seed0`, code commit `7f3d509a37ff`.

## Gate outcome (SR1): **FAIL**

33 sample(s) have an alignment ERROR (see 'ERROR samples').

## Dataset-wide checks (all 2,281 samples)

| Check | OK | SUSPECT | ERROR | ASR-INCONCLUSIVE | Key statistic |
|---|---:|---:|---:|---:|---|
| I1 identity (csv, pkl, raw clip) | 2281 | 0 | 0 | 0 | exact |
| I2 tokens ↔ transcript | 2281 | 0 | 0 | 0 | 2271 exact token matches |
| I3 text features ↔ tokens | 2281 | 0 | 0 | 0 | median cos_own 1.0000 vs median max control 0.5245 |
| I4 audio length ↔ duration | 2281 | 0 | 0 | 0 | reference rate 43.33 frames/s (train); median |deviation| 0.3% |
| I5 audio features ↔ clip audio | 2022 | 239 | 20 | 0 | median s_own 0.764 vs median max control 0.481 |
| I6 speech ↔ transcript (ASR) | 2136 | 0 | 13 | 132 | median recall_own 0.857 |
| I7 visual length ↔ clip | 2281 | 0 | 0 | 0 | Spearman ρ(vision_len, duration) 0.988 |
| I8 shared feature arrays | 2281 | 0 | 0 | 0 | 13 groups |

Samples SUSPECT in at least one of I2–I7: **239** (10.48%; NEEDS-JUDGEMENT above 2%). Spearman ρ(vision_len, duration) = **0.988** (minimum 0.3).

## Shared feature arrays (I8)

| Modality | Samples (split) | Media check | Classification |
|---|---|---|---|
| text | `video_0024$_$0116` (train), `video_0029$_$0024` (train) | transcripts equal | same transcript (OK; may be different clips with the same words) |
| text | `video_0046$_$0048` (valid), `video_0046$_$0050` (valid) | transcripts equal | same transcript (OK; may be different clips with the same words) |
| text | `video_0048$_$0014` (test), `video_0060$_$0041` (train) | transcripts equal | same transcript (OK; may be different clips with the same words) |
| text | `video_0049$_$0007` (test), `video_0049$_$0008` (train) | transcripts equal | same transcript (OK; may be different clips with the same words) |
| text | `video_0049$_$0011` (train), `video_0049$_$0012` (train) | transcripts equal | same transcript (OK; may be different clips with the same words) |
| text | `video_0053$_$0039` (train), `video_0054$_$0187` (train) | transcripts equal | same transcript (OK; may be different clips with the same words) |
| audio | `video_0049$_$0007` (test), `video_0049$_$0008` (train) | decoded PCM equal | duplicate clip (OK) |
| audio | `video_0049$_$0011` (train), `video_0049$_$0012` (train) | decoded PCM equal | duplicate clip (OK) |
| visual | `video_0006$_$0008` (valid), `video_0056$_$0065` (train) | — | feature-extraction failure (degenerate array; P03/P04) |
| visual | `video_0024$_$0026` (valid), `video_0040$_$0009` (train) | — | feature-extraction failure (degenerate array; P03/P04) |
| visual | `video_0024$_$0068` (valid), `video_0056$_$0015` (valid) | — | feature-extraction failure (degenerate array; P03/P04) |
| visual | `video_0049$_$0007` (test), `video_0049$_$0008` (train) | decoded video MD5 equal | duplicate clip (OK) |
| visual | `video_0049$_$0011` (train), `video_0049$_$0012` (train) | decoded video MD5 equal | duplicate clip (OK) |

## SUSPECT samples

| Sample | Split | Checks | Detail |
|---|---|---|---|
| `video_0001$_$0012` | valid | I5 | I5 s_own=0.37 max_ctrl=0.42 best_same_video=0.5192858842025474 |
| `video_0001$_$0014` | train | I5 | I5 s_own=0.54 max_ctrl=0.57 best_same_video=0.48145521682848386 |
| `video_0002$_$0012` | train | I5 | I5 s_own=0.29 max_ctrl=0.45 best_same_video=0.5954142938208641 |
| `video_0002$_$0025` | test | I5 | I5 s_own=0.53 max_ctrl=0.55 best_same_video=0.5359056575626441 |
| `video_0005$_$0004` | train | I5 | I5 s_own=0.58 max_ctrl=0.62 best_same_video=0.6662029315442942 |
| `video_0007$_$0001` | train | I5 | I5 s_own=0.43 max_ctrl=0.44 best_same_video=0.5114617377198002 |
| `video_0007$_$0010` | valid | I5 | I5 s_own=0.46 max_ctrl=0.63 best_same_video=0.5718591648394364 |
| `video_0009$_$0002` | train | I5 | I5 s_own=0.54 max_ctrl=0.59 best_same_video=0.6705307144743271 |
| `video_0009$_$0028` | test | I5 | I5 s_own=0.52 max_ctrl=0.58 best_same_video=0.6705270696148528 |
| `video_0009$_$0035` | train | I5 | I5 s_own=0.35 max_ctrl=0.36 best_same_video=0.5586790668882953 |
| `video_0009$_$0039` | train | I5 | I5 s_own=0.32 max_ctrl=0.46 best_same_video=0.5273065269270251 |
| `video_0009$_$0041` | train | I5 | I5 s_own=0.46 max_ctrl=0.51 best_same_video=0.6153329800746419 |
| `video_0011$_$0030` | valid | I5 | I5 s_own=0.45 max_ctrl=0.50 best_same_video=0.5213628183103268 |
| `video_0012$_$0002` | train | I5 | I5 s_own=0.62 max_ctrl=0.67 best_same_video=0.49828967775682675 |
| `video_0012$_$0003` | train | I5 | I5 s_own=0.73 max_ctrl=0.78 best_same_video=0.7768548282098379 |
| `video_0012$_$0007` | valid | I5 | I5 s_own=0.36 max_ctrl=0.69 best_same_video=0.6471901183308559 |
| `video_0012$_$0008` | train | I5 | I5 s_own=0.64 max_ctrl=0.68 best_same_video=0.6014794421657692 |
| `video_0012$_$0012` | test | I5 | I5 s_own=0.42 max_ctrl=0.49 best_same_video=0.6017414072807792 |
| `video_0012$_$0013` | train | I5 | I5 s_own=0.57 max_ctrl=0.71 best_same_video=0.6163249324342542 |
| `video_0012$_$0014` | valid | I5 | I5 s_own=0.51 max_ctrl=0.61 best_same_video=0.5164752125682858 |
| `video_0012$_$0017` | valid | I5 | I5 s_own=0.44 max_ctrl=0.52 best_same_video=0.6844991995790762 |
| `video_0012$_$0018` | test | I5 | I5 s_own=0.50 max_ctrl=0.57 best_same_video=0.5479642888843852 |
| `video_0012$_$0020` | train | I5 | I5 s_own=0.44 max_ctrl=0.47 best_same_video=0.6881113809614186 |
| `video_0013$_$0007` | train | I5 | I5 s_own=0.51 max_ctrl=0.58 best_same_video=0.5847668176379761 |
| `video_0013$_$0022` | train | I5 | I5 s_own=0.49 max_ctrl=0.56 best_same_video=0.6249412251324792 |
| `video_0013$_$0032` | train | I5 | I5 s_own=0.59 max_ctrl=0.63 best_same_video=0.703770104828946 |
| `video_0013$_$0035` | test | I5 | I5 s_own=0.52 max_ctrl=0.57 best_same_video=0.6734990155247649 |
| `video_0014$_$0008` | valid | I5 | I5 s_own=0.30 max_ctrl=0.50 best_same_video=0.5589879405769432 |
| `video_0014$_$0015` | test | I5 | I5 s_own=0.74 max_ctrl=0.76 best_same_video=0.4364115223703364 |
| `video_0014$_$0017` | valid | I5 | I5 s_own=0.42 max_ctrl=0.49 best_same_video=0.6977712270330789 |
| `video_0014$_$0024` | valid | I5 | I5 s_own=0.29 max_ctrl=0.55 best_same_video=0.6395398458782662 |
| `video_0014$_$0025` | train | I5 | I5 s_own=0.26 max_ctrl=0.57 best_same_video=0.55405941148307 |
| `video_0014$_$0028` | test | I5 | I5 s_own=0.75 max_ctrl=0.78 best_same_video=0.8119159479662916 |
| `video_0014$_$0030` | valid | I5 | I5 s_own=0.55 max_ctrl=0.74 best_same_video=0.6902596223527476 |
| `video_0015$_$0003` | test | I5 | I5 s_own=0.69 max_ctrl=0.70 best_same_video=0.7709151804399574 |
| `video_0015$_$0006` | valid | I5 | I5 s_own=0.75 max_ctrl=0.80 best_same_video=0.6590969038950243 |
| `video_0015$_$0034` | train | I5 | I5 s_own=0.55 max_ctrl=0.57 best_same_video=0.7065714755090206 |
| `video_0015$_$0038` | train | I5 | I5 s_own=0.48 max_ctrl=0.51 best_same_video=0.6662979482404093 |
| `video_0016$_$0022` | test | I5 | I5 s_own=0.36 max_ctrl=0.47 best_same_video=0.4982429623914534 |
| `video_0017$_$0006` | train | I5 | I5 s_own=0.29 max_ctrl=0.34 best_same_video=0.34837912577997104 |
| `video_0018$_$0002` | train | I5 | I5 s_own=0.58 max_ctrl=0.69 best_same_video=0.6422485551085205 |
| `video_0018$_$0004` | train | I5 | I5 s_own=0.42 max_ctrl=0.60 best_same_video=0.5928938561957202 |
| `video_0018$_$0005` | train | I5 | I5 s_own=0.60 max_ctrl=0.78 best_same_video=0.5903256264830151 |
| `video_0018$_$0006` | valid | I5 | I5 s_own=0.60 max_ctrl=0.75 best_same_video=0.48616709786680357 |
| `video_0018$_$0007` | train | I5 | I5 s_own=0.67 max_ctrl=0.67 best_same_video=0.7613496386156777 |
| `video_0018$_$0009` | train | I5 | I5 s_own=0.44 max_ctrl=0.64 best_same_video=0.4854182635509955 |
| `video_0018$_$0010` | train | I5 | I5 s_own=0.52 max_ctrl=0.62 best_same_video=0.6053476141803216 |
| `video_0018$_$0011` | train | I5 | I5 s_own=0.27 max_ctrl=0.45 best_same_video=0.40983787165294605 |
| `video_0019$_$0002` | test | I5 | I5 s_own=0.65 max_ctrl=0.72 best_same_video=0.5987087974589278 |
| `video_0019$_$0004` | train | I5 | I5 s_own=0.30 max_ctrl=0.41 best_same_video=0.5403813865621931 |
| `video_0020$_$0013` | test | I5 | I5 s_own=0.35 max_ctrl=0.59 best_same_video=0.6102754527729667 |
| `video_0021$_$0003` | test | I5 | I5 s_own=0.61 max_ctrl=0.63 best_same_video=0.5790310887100094 |
| `video_0021$_$0010` | valid | I5 | I5 s_own=0.38 max_ctrl=0.45 best_same_video=0.42889397195824563 |
| `video_0023$_$0021` | train | I5 | I5 s_own=0.31 max_ctrl=0.55 best_same_video=0.5393953552070536 |
| `video_0023$_$0036` | train | I5 | I5 s_own=0.34 max_ctrl=0.56 best_same_video=0.6616246409850479 |
| `video_0023$_$0038` | train | I5 | I5 s_own=0.60 max_ctrl=0.63 best_same_video=0.6514849140673111 |
| `video_0024$_$0003` | train | I5 | I5 s_own=0.77 max_ctrl=0.90 best_same_video=0.7808846095648528 |
| `video_0024$_$0010` | test | I5 | I5 s_own=0.40 max_ctrl=0.53 best_same_video=0.6053705950570176 |
| `video_0024$_$0011` | train | I5 | I5 s_own=0.46 max_ctrl=0.54 best_same_video=0.6843044558181903 |
| `video_0024$_$0012` | train | I5 | I5 s_own=0.37 max_ctrl=0.49 best_same_video=0.6348640870450706 |
| `video_0024$_$0013` | valid | I5 | I5 s_own=0.34 max_ctrl=0.48 best_same_video=0.6945255127405267 |
| `video_0024$_$0066` | train | I5 | I5 s_own=0.63 max_ctrl=0.69 best_same_video=0.773557958237435 |
| `video_0024$_$0069` | valid | I5 | I5 s_own=0.39 max_ctrl=0.41 best_same_video=0.574272647552164 |
| `video_0024$_$0109` | train | I5 | I5 s_own=0.70 max_ctrl=0.76 best_same_video=0.652522772771656 |
| `video_0025$_$0009` | valid | I5 | I5 s_own=0.68 max_ctrl=0.74 best_same_video=0.8225728079599499 |
| `video_0025$_$0013` | test | I5 | I5 s_own=0.58 max_ctrl=0.61 best_same_video=0.656432469516427 |
| `video_0025$_$0028` | train | I5 | I5 s_own=0.65 max_ctrl=0.67 best_same_video=0.7902498545296652 |
| `video_0026$_$0011` | valid | I5 | I5 s_own=0.38 max_ctrl=0.47 best_same_video=0.6251988170459345 |
| `video_0027$_$0007` | train | I5 | I5 s_own=0.25 max_ctrl=0.45 best_same_video=0.48692008858546393 |
| `video_0028$_$0004` | test | I5 | I5 s_own=0.66 max_ctrl=0.66 best_same_video=0.7118941344117445 |
| `video_0028$_$0005` | valid | I5 | I5 s_own=0.40 max_ctrl=0.46 best_same_video=0.4619373867036591 |
| `video_0029$_$0003` | train | I5 | I5 s_own=0.44 max_ctrl=0.66 best_same_video=0.6519992938243557 |
| `video_0029$_$0019` | test | I5 | I5 s_own=0.21 max_ctrl=0.36 best_same_video=0.4386719495877749 |
| `video_0029$_$0024` | train | I5 | I5 s_own=0.56 max_ctrl=0.61 best_same_video=0.6353828384721624 |
| `video_0030$_$0015` | test | I5 | I5 s_own=0.60 max_ctrl=0.73 best_same_video=0.7239587226118004 |
| `video_0030$_$0020` | train | I5 | I5 s_own=0.25 max_ctrl=0.40 best_same_video=0.6038087274603562 |
| `video_0031$_$0003` | valid | I5 | I5 s_own=0.28 max_ctrl=0.33 best_same_video=0.5265407075889931 |
| `video_0031$_$0012` | train | I5 | I5 s_own=0.44 max_ctrl=0.45 best_same_video=0.6546978320493662 |
| `video_0033$_$0004` | train | I5 | I5 s_own=0.24 max_ctrl=0.38 best_same_video=0.3344335835985286 |
| `video_0034$_$0010` | train | I5 | I5 s_own=0.45 max_ctrl=0.63 best_same_video=0.5902672965745906 |
| `video_0034$_$0011` | train | I5 | I5 s_own=0.40 max_ctrl=0.46 best_same_video=0.4958344823027355 |
| `video_0034$_$0012` | train | I5 | I5 s_own=0.45 max_ctrl=0.59 best_same_video=0.3349732236478765 |
| `video_0034$_$0013` | test | I5 | I5 s_own=0.40 max_ctrl=0.40 best_same_video=0.4407685100756026 |
| `video_0034$_$0020` | valid | I5 | I5 s_own=0.43 max_ctrl=0.47 best_same_video=0.40028177871529785 |
| `video_0034$_$0021` | train | I5 | I5 s_own=0.40 max_ctrl=0.41 best_same_video=0.3424275463029743 |
| `video_0035$_$0004` | train | I5 | I5 s_own=0.26 max_ctrl=0.50 best_same_video=0.4717168128013254 |
| `video_0035$_$0018` | valid | I5 | I5 s_own=0.48 max_ctrl=0.53 best_same_video=0.47040272660909943 |
| `video_0035$_$0034` | train | I5 | I5 s_own=0.41 max_ctrl=0.50 best_same_video=0.4245112367833731 |
| `video_0036$_$0007` | valid | I5 | I5 s_own=0.43 max_ctrl=0.61 best_same_video=0.4783071972218809 |
| `video_0036$_$0025` | valid | I5 | I5 s_own=0.20 max_ctrl=0.29 best_same_video=0.5727073336786305 |
| `video_0036$_$0026` | train | I5 | I5 s_own=0.23 max_ctrl=0.39 best_same_video=0.50004504375855 |
| `video_0036$_$0027` | valid | I5 | I5 s_own=0.48 max_ctrl=0.68 best_same_video=0.6322481810022389 |
| `video_0036$_$0031` | train | I5 | I5 s_own=0.63 max_ctrl=0.64 best_same_video=0.6450723082968273 |
| `video_0037$_$0014` | train | I5 | I5 s_own=0.37 max_ctrl=0.56 best_same_video=0.6602024151054752 |
| `video_0037$_$0016` | valid | I5 | I5 s_own=0.65 max_ctrl=0.70 best_same_video=0.7502303374952713 |
| `video_0037$_$0024` | train | I5 | I5 s_own=0.75 max_ctrl=0.81 best_same_video=0.822647495856908 |
| `video_0037$_$0025` | test | I5 | I5 s_own=0.55 max_ctrl=0.65 best_same_video=0.5941253170281078 |
| `video_0038$_$0011` | valid | I5 | I5 s_own=0.71 max_ctrl=0.73 best_same_video=0.7350912411949694 |
| `video_0038$_$0014` | train | I5 | I5 s_own=0.70 max_ctrl=0.71 best_same_video=0.7333194523646341 |
| `video_0038$_$0017` | train | I5 | I5 s_own=0.44 max_ctrl=0.45 best_same_video=0.6511771052305694 |
| `video_0038$_$0035` | valid | I5 | I5 s_own=0.46 max_ctrl=0.58 best_same_video=0.6797677581132424 |
| `video_0038$_$0036` | valid | I5 | I5 s_own=0.51 max_ctrl=0.55 best_same_video=0.7029638223734631 |
| `video_0038$_$0039` | train | I5 | I5 s_own=0.50 max_ctrl=0.63 best_same_video=0.6409665805371604 |
| `video_0038$_$0040` | train | I5 | I5 s_own=0.60 max_ctrl=0.67 best_same_video=0.7007716130226717 |
| `video_0038$_$0041` | valid | I5 | I5 s_own=0.61 max_ctrl=0.63 best_same_video=0.6980915004107192 |
| `video_0038$_$0046` | train | I5 | I5 s_own=0.62 max_ctrl=0.72 best_same_video=0.7344661594714994 |
| `video_0040$_$0002` | valid | I5 | I5 s_own=0.68 max_ctrl=0.75 best_same_video=0.7601968053672523 |
| `video_0041$_$0025` | train | I5 | I5 s_own=0.26 max_ctrl=0.48 best_same_video=0.5348388859714105 |
| `video_0043$_$0007` | train | I5 | I5 s_own=0.51 max_ctrl=0.57 best_same_video=0.4563968593702028 |
| `video_0043$_$0036` | train | I5 | I5 s_own=0.61 max_ctrl=0.67 best_same_video=0.6349300114118942 |
| `video_0043$_$0037` | train | I5 | I5 s_own=0.49 max_ctrl=0.71 best_same_video=0.6824222749560459 |
| `video_0043$_$0051` | train | I5 | I5 s_own=0.29 max_ctrl=0.33 best_same_video=0.37873875490112635 |
| `video_0043$_$0052` | test | I5 | I5 s_own=0.40 max_ctrl=0.42 best_same_video=0.4362769335504044 |
| `video_0043$_$0060` | train | I5 | I5 s_own=0.35 max_ctrl=0.54 best_same_video=0.5786285718234738 |
| `video_0045$_$0012` | train | I5 | I5 s_own=0.39 max_ctrl=0.40 best_same_video=0.5569332029662707 |
| `video_0046$_$0015` | train | I5 | I5 s_own=0.54 max_ctrl=0.54 best_same_video=0.5131661240282651 |
| `video_0046$_$0018` | train | I5 | I5 s_own=0.50 max_ctrl=0.57 best_same_video=0.5088170958328635 |
| `video_0046$_$0027` | train | I5 | I5 s_own=0.50 max_ctrl=0.60 best_same_video=0.5192594649263276 |
| `video_0046$_$0037` | test | I5 | I5 s_own=0.46 max_ctrl=0.48 best_same_video=0.4192084258718402 |
| `video_0046$_$0064` | test | I5 | I5 s_own=0.55 max_ctrl=0.68 best_same_video=0.5434987444635909 |
| `video_0047$_$0053` | train | I5 | I5 s_own=0.51 max_ctrl=0.53 best_same_video=0.5335301238625701 |
| `video_0047$_$0057` | train | I5 | I5 s_own=0.73 max_ctrl=0.80 best_same_video=0.8566114879784031 |
| `video_0047$_$0067` | test | I5 | I5 s_own=0.57 max_ctrl=0.63 best_same_video=0.7494594340466948 |
| `video_0048$_$0001` | valid | I5 | I5 s_own=0.48 max_ctrl=0.57 best_same_video=0.6057410948236361 |
| `video_0051$_$0001` | test | I5 | I5 s_own=0.38 max_ctrl=0.46 best_same_video=0.5926693230300255 |
| `video_0051$_$0004` | valid | I5 | I5 s_own=0.50 max_ctrl=0.55 best_same_video=0.632411730420615 |
| `video_0051$_$0006` | train | I5 | I5 s_own=0.43 max_ctrl=0.59 best_same_video=0.6757857004231894 |
| `video_0051$_$0007` | train | I5 | I5 s_own=0.48 max_ctrl=0.51 best_same_video=0.6063156182163417 |
| `video_0051$_$0008` | train | I5 | I5 s_own=0.58 max_ctrl=0.61 best_same_video=0.6414417112528723 |
| `video_0051$_$0009` | train | I5 | I5 s_own=0.51 max_ctrl=0.54 best_same_video=0.518657786485707 |
| `video_0051$_$0010` | train | I5 | I5 s_own=0.31 max_ctrl=0.39 best_same_video=0.4905878363863515 |
| `video_0051$_$0011` | train | I5 | I5 s_own=0.39 max_ctrl=0.58 best_same_video=0.6566676295022384 |
| `video_0051$_$0015` | test | I5 | I5 s_own=0.27 max_ctrl=0.36 best_same_video=0.5052731854922287 |
| `video_0051$_$0016` | valid | I5 | I5 s_own=0.44 max_ctrl=0.57 best_same_video=0.5930751680721195 |
| `video_0051$_$0018` | test | I5 | I5 s_own=0.40 max_ctrl=0.62 best_same_video=0.629025810410563 |
| `video_0051$_$0019` | valid | I5 | I5 s_own=0.53 max_ctrl=0.62 best_same_video=0.6996814273837217 |
| `video_0051$_$0021` | train | I5 | I5 s_own=0.67 max_ctrl=0.76 best_same_video=0.7842645375886046 |
| `video_0051$_$0026` | train | I5 | I5 s_own=0.53 max_ctrl=0.54 best_same_video=0.6247998644002246 |
| `video_0051$_$0027` | train | I5 | I5 s_own=0.69 max_ctrl=0.82 best_same_video=0.8719368224555009 |
| `video_0051$_$0028` | valid | I5 | I5 s_own=0.50 max_ctrl=0.65 best_same_video=0.5643474191669156 |
| `video_0051$_$0033` | train | I5 | I5 s_own=0.58 max_ctrl=0.63 best_same_video=0.5665393883429478 |
| `video_0051$_$0035` | train | I5 | I5 s_own=0.76 max_ctrl=0.80 best_same_video=0.8067842676382654 |
| `video_0051$_$0038` | test | I5 | I5 s_own=0.73 max_ctrl=0.80 best_same_video=0.8710752699155558 |
| `video_0051$_$0041` | test | I5 | I5 s_own=0.33 max_ctrl=0.39 best_same_video=0.47889163782045135 |
| `video_0051$_$0043` | train | I5 | I5 s_own=0.50 max_ctrl=0.52 best_same_video=0.5681451481716611 |
| `video_0051$_$0044` | train | I5 | I5 s_own=0.37 max_ctrl=0.58 best_same_video=0.6200736734854538 |
| `video_0051$_$0049` | train | I5 | I5 s_own=0.41 max_ctrl=0.51 best_same_video=0.5150226235231735 |
| `video_0051$_$0050` | train | I5 | I5 s_own=0.35 max_ctrl=0.39 best_same_video=0.49135961412598494 |
| `video_0051$_$0052` | train | I5 | I5 s_own=0.26 max_ctrl=0.47 best_same_video=0.5529434282965271 |
| `video_0051$_$0053` | test | I5 | I5 s_own=0.46 max_ctrl=0.51 best_same_video=0.4882524708890442 |
| `video_0051$_$0055` | test | I5 | I5 s_own=0.44 max_ctrl=0.52 best_same_video=0.5957720717917979 |
| `video_0051$_$0057` | train | I5 | I5 s_own=0.40 max_ctrl=0.54 best_same_video=0.6876098157843491 |
| `video_0051$_$0058` | train | I5 | I5 s_own=0.63 max_ctrl=0.73 best_same_video=0.7388659286919208 |
| `video_0051$_$0061` | train | I5 | I5 s_own=0.31 max_ctrl=0.40 best_same_video=0.5476671231750181 |
| `video_0051$_$0062` | train | I5 | I5 s_own=0.46 max_ctrl=0.46 best_same_video=0.476592709732898 |
| `video_0051$_$0064` | valid | I5 | I5 s_own=0.35 max_ctrl=0.41 best_same_video=0.665233468690991 |
| `video_0051$_$0065` | valid | I5 | I5 s_own=0.34 max_ctrl=0.52 best_same_video=0.5113438750858859 |
| `video_0051$_$0066` | train | I5 | I5 s_own=0.74 max_ctrl=0.78 best_same_video=0.9053062420361162 |
| `video_0051$_$0067` | train | I5 | I5 s_own=0.44 max_ctrl=0.56 best_same_video=0.6229515946226041 |
| `video_0052$_$0012` | valid | I5 | I5 s_own=0.56 max_ctrl=0.58 best_same_video=0.723212295383856 |
| `video_0052$_$0014` | train | I5 | I5 s_own=0.59 max_ctrl=0.63 best_same_video=0.6779261428894193 |
| `video_0052$_$0015` | train | I5 | I5 s_own=0.31 max_ctrl=0.54 best_same_video=0.6689861047187559 |
| `video_0052$_$0019` | train | I5 | I5 s_own=0.35 max_ctrl=0.39 best_same_video=0.5034961529790662 |
| `video_0052$_$0025` | valid | I5 | I5 s_own=0.47 max_ctrl=0.54 best_same_video=0.6856615851592943 |
| `video_0052$_$0026` | test | I5 | I5 s_own=0.37 max_ctrl=0.54 best_same_video=0.5155781745139686 |
| `video_0052$_$0030` | train | I5 | I5 s_own=0.45 max_ctrl=0.45 best_same_video=0.5937755879659145 |
| `video_0053$_$0035` | valid | I5 | I5 s_own=0.46 max_ctrl=0.57 best_same_video=0.5151281224956314 |
| `video_0053$_$0045` | train | I5 | I5 s_own=0.35 max_ctrl=0.35 best_same_video=0.44381720472443453 |
| `video_0053$_$0047` | test | I5 | I5 s_own=0.52 max_ctrl=0.54 best_same_video=0.49140303137963903 |
| `video_0054$_$0001` | train | I5 | I5 s_own=0.43 max_ctrl=0.55 best_same_video=0.6410845935877983 |
| `video_0054$_$0004` | train | I5 | I5 s_own=0.39 max_ctrl=0.41 best_same_video=0.5346476057216344 |
| `video_0054$_$0008` | test | I5 | I5 s_own=0.62 max_ctrl=0.71 best_same_video=0.7732137036918304 |
| `video_0054$_$0012` | train | I5 | I5 s_own=0.39 max_ctrl=0.47 best_same_video=0.5444487699105807 |
| `video_0054$_$0014` | train | I5 | I5 s_own=0.43 max_ctrl=0.52 best_same_video=0.5663787979084417 |
| `video_0054$_$0015` | train | I5 | I5 s_own=0.54 max_ctrl=0.56 best_same_video=0.6466957560631474 |
| `video_0054$_$0016` | train | I5 | I5 s_own=0.47 max_ctrl=0.54 best_same_video=0.544619288995716 |
| `video_0054$_$0019` | test | I5 | I5 s_own=0.41 max_ctrl=0.45 best_same_video=0.5967861879188133 |
| `video_0054$_$0027` | train | I5 | I5 s_own=0.45 max_ctrl=0.50 best_same_video=0.6072348260697944 |
| `video_0054$_$0028` | test | I5 | I5 s_own=0.62 max_ctrl=0.77 best_same_video=0.6957338876974183 |
| `video_0054$_$0029` | train | I5 | I5 s_own=0.27 max_ctrl=0.50 best_same_video=0.6046461401060367 |
| `video_0054$_$0033` | train | I5 | I5 s_own=0.53 max_ctrl=0.54 best_same_video=0.5141412756893705 |
| `video_0054$_$0042` | train | I5 | I5 s_own=0.72 max_ctrl=0.74 best_same_video=0.5935859194702156 |
| `video_0054$_$0043` | train | I5 | I5 s_own=0.51 max_ctrl=0.54 best_same_video=0.4905441383619701 |
| `video_0054$_$0045` | train | I5 | I5 s_own=0.52 max_ctrl=0.61 best_same_video=0.5535316847998456 |
| `video_0054$_$0046` | valid | I5 | I5 s_own=0.57 max_ctrl=0.60 best_same_video=0.5931065346393473 |
| `video_0054$_$0048` | test | I5 | I5 s_own=0.38 max_ctrl=0.50 best_same_video=0.5665431538576765 |
| `video_0054$_$0055` | train | I5 | I5 s_own=0.38 max_ctrl=0.46 best_same_video=0.5481195522012954 |
| `video_0054$_$0056` | train | I5 | I5 s_own=0.39 max_ctrl=0.44 best_same_video=0.5965530570693784 |
| `video_0054$_$0064` | valid | I5 | I5 s_own=0.38 max_ctrl=0.40 best_same_video=0.5886494585210602 |
| `video_0054$_$0065` | train | I5 | I5 s_own=0.30 max_ctrl=0.51 best_same_video=0.6115001506143107 |
| `video_0054$_$0066` | test | I5 | I5 s_own=0.50 max_ctrl=0.50 best_same_video=0.60666646937653 |
| `video_0054$_$0078` | train | I5 | I5 s_own=0.45 max_ctrl=0.45 best_same_video=0.5807653800150138 |
| `video_0054$_$0080` | test | I5 | I5 s_own=0.41 max_ctrl=0.53 best_same_video=0.5703676960151962 |
| `video_0054$_$0081` | train | I5 | I5 s_own=0.35 max_ctrl=0.47 best_same_video=0.6349271318513423 |
| `video_0054$_$0090` | train | I5 | I5 s_own=0.52 max_ctrl=0.55 best_same_video=0.5740099784900147 |
| `video_0054$_$0101` | train | I5 | I5 s_own=0.49 max_ctrl=0.53 best_same_video=0.5399689305967454 |
| `video_0054$_$0102` | train | I5 | I5 s_own=0.60 max_ctrl=0.61 best_same_video=0.7347470473568016 |
| `video_0054$_$0103` | test | I5 | I5 s_own=0.45 max_ctrl=0.58 best_same_video=0.6466890819360255 |
| `video_0054$_$0105` | train | I5 | I5 s_own=0.31 max_ctrl=0.54 best_same_video=0.6987085749400581 |
| `video_0054$_$0109` | test | I5 | I5 s_own=0.56 max_ctrl=0.67 best_same_video=0.5650633019077734 |
| `video_0054$_$0113` | train | I5 | I5 s_own=0.40 max_ctrl=0.41 best_same_video=0.5178548375757186 |
| `video_0054$_$0116` | test | I5 | I5 s_own=0.32 max_ctrl=0.58 best_same_video=0.6215674678533456 |
| `video_0054$_$0117` | train | I5 | I5 s_own=0.36 max_ctrl=0.53 best_same_video=0.48860182879980885 |
| `video_0054$_$0119` | train | I5 | I5 s_own=0.32 max_ctrl=0.44 best_same_video=0.47020342435345686 |
| `video_0054$_$0120` | valid | I5 | I5 s_own=0.43 max_ctrl=0.45 best_same_video=0.6315415125541978 |
| `video_0054$_$0121` | train | I5 | I5 s_own=0.20 max_ctrl=0.41 best_same_video=0.5025201397280789 |
| `video_0054$_$0124` | test | I5 | I5 s_own=0.29 max_ctrl=0.49 best_same_video=0.5228693978522736 |
| `video_0054$_$0128` | valid | I5 | I5 s_own=0.49 max_ctrl=0.53 best_same_video=0.5654022967133646 |
| `video_0054$_$0130` | train | I5 | I5 s_own=0.43 max_ctrl=0.46 best_same_video=0.6065798913285187 |
| `video_0054$_$0131` | train | I5 | I5 s_own=0.41 max_ctrl=0.49 best_same_video=0.5643467279055531 |
| `video_0054$_$0134` | valid | I5 | I5 s_own=0.40 max_ctrl=0.57 best_same_video=0.542667992915556 |
| `video_0054$_$0136` | train | I5 | I5 s_own=0.53 max_ctrl=0.53 best_same_video=0.635747860893852 |
| `video_0054$_$0139` | train | I5 | I5 s_own=0.35 max_ctrl=0.42 best_same_video=0.565505103091861 |
| `video_0054$_$0142` | train | I5 | I5 s_own=0.40 max_ctrl=0.42 best_same_video=0.5449992732842903 |
| `video_0054$_$0145` | valid | I5 | I5 s_own=0.54 max_ctrl=0.58 best_same_video=0.6413536218934786 |
| `video_0054$_$0150` | train | I5 | I5 s_own=0.50 max_ctrl=0.54 best_same_video=0.5810187588213147 |
| `video_0054$_$0152` | train | I5 | I5 s_own=0.33 max_ctrl=0.65 best_same_video=0.5939945679182237 |
| `video_0054$_$0159` | train | I5 | I5 s_own=0.74 max_ctrl=0.74 best_same_video=0.7613453036868963 |
| `video_0054$_$0175` | train | I5 | I5 s_own=0.61 max_ctrl=0.61 best_same_video=0.641293973216202 |
| `video_0054$_$0180` | train | I5 | I5 s_own=0.44 max_ctrl=0.51 best_same_video=0.6652481296306483 |
| `video_0054$_$0181` | train | I5 | I5 s_own=0.63 max_ctrl=0.64 best_same_video=0.6318342092988432 |
| `video_0054$_$0182` | train | I5 | I5 s_own=0.61 max_ctrl=0.80 best_same_video=0.7138070516022366 |
| `video_0054$_$0184` | valid | I5 | I5 s_own=0.42 max_ctrl=0.50 best_same_video=0.5664277978658373 |
| `video_0055$_$0002` | valid | I5 | I5 s_own=0.50 max_ctrl=0.55 best_same_video=0.6043161405900339 |
| `video_0055$_$0003` | train | I5 | I5 s_own=0.61 max_ctrl=0.65 best_same_video=0.6454318583463158 |
| `video_0055$_$0005` | test | I5 | I5 s_own=0.56 max_ctrl=0.65 best_same_video=0.7223616549165962 |
| `video_0055$_$0017` | train | I5 | I5 s_own=0.84 max_ctrl=0.86 best_same_video=0.7466536219069732 |
| `video_0055$_$0028` | test | I5 | I5 s_own=0.56 max_ctrl=0.71 best_same_video=0.7144393099960223 |
| `video_0056$_$0055` | test | I5 | I5 s_own=0.67 max_ctrl=0.82 best_same_video=0.8599704999884028 |
| `video_0056$_$0068` | test | I5 | I5 s_own=0.82 max_ctrl=0.82 best_same_video=0.8392363957562611 |
| `video_0057$_$0002` | test | I5 | I5 s_own=0.61 max_ctrl=0.62 best_same_video=0.4883030309676291 |
| `video_0057$_$0012` | train | I5 | I5 s_own=0.46 max_ctrl=0.49 best_same_video=0.5005099947452942 |
| `video_0059$_$0002` | valid | I5 | I5 s_own=0.78 max_ctrl=0.83 best_same_video=0.6004622724613466 |
| `video_0059$_$0013` | train | I5 | I5 s_own=0.57 max_ctrl=0.62 best_same_video=0.48864006163126855 |
| `video_0060$_$0041` | train | I5 | I5 s_own=0.81 max_ctrl=0.86 best_same_video=0.7585247213748147 |

## ERROR samples

| Sample | Split | Checks | Detail |
|---|---|---|---|
| `video_0009$_$0003` | test | I5 | I5 s_own=0.55 max_ctrl=0.60 best_same_video=0.8753054738968767 |
| `video_0009$_$0005` | train | I5 | I5 s_own=0.62 max_ctrl=0.76 best_same_video=0.8514246233473004 |
| `video_0009$_$0029` | train | I5 | I5 s_own=0.34 max_ctrl=0.65 best_same_video=0.7088901609910699 |
| `video_0012$_$0004` | train | I6 | I5 s_own=0.38 max_ctrl=0.70 best_same_video=0.620607656221986; I6 recall_own=0.0 best_other=0.60 (video_0007$_$0003) |
| `video_0012$_$0010` | train | I6 | I5 s_own=0.50 max_ctrl=0.68 best_same_video=0.5874864325302893; I6 recall_own=0.5 best_other=0.80 (video_0059$_$0007) |
| `video_0013$_$0027` | valid | I5 | I5 s_own=0.49 max_ctrl=0.76 best_same_video=0.7104522268702707 |
| `video_0024$_$0089` | train | I5 | I5 s_own=0.52 max_ctrl=0.51 best_same_video=0.7437356662259396 |
| `video_0024$_$0102` | train | I5 | I5 s_own=0.59 max_ctrl=0.62 best_same_video=0.808882280989638 |
| `video_0025$_$0034` | train | I5 | I5 s_own=0.59 max_ctrl=0.62 best_same_video=0.8512692045079572 |
| `video_0026$_$0009` | test | I6 | I5 s_own=0.30 max_ctrl=0.47 best_same_video=0.4822850864972415; I6 recall_own=0.5882352941176471 best_other=1.00 (video_0048$_$0014) |
| `video_0026$_$0023` | train | I6 | I6 recall_own=0.16666666666666666 best_other=0.60 (video_0051$_$0027) |
| `video_0027$_$0010` | valid | I6 | I6 recall_own=0.08333333333333333 best_other=0.65 (video_0026$_$0009) |
| `video_0027$_$0043` | train | I6 | I6 recall_own=0.5625 best_other=1.00 (video_0053$_$0030) |
| `video_0027$_$0044` | train | I6 | I5 s_own=0.51 max_ctrl=0.75 best_same_video=0.6302176512433393; I6 recall_own=0.3076923076923077 best_other=0.80 (video_0053$_$0030) |
| `video_0032$_$0023` | train | I6 | I6 recall_own=0.25 best_other=0.60 (video_0056$_$0033) |
| `video_0040$_$0003` | valid | I5 | I5 s_own=0.47 max_ctrl=0.61 best_same_video=0.7209826398749989 |
| `video_0041$_$0006` | valid | I6 | I6 recall_own=0.5 best_other=0.83 (video_0056$_$0060) |
| `video_0041$_$0029` | train | I6 | I6 recall_own=0.15789473684210525 best_other=0.67 (video_0015$_$0023) |
| `video_0041$_$0030` | valid | I6 | I6 recall_own=0.0 best_other=0.67 (video_0054$_$0007) |
| `video_0042$_$0009` | train | I5 | I5 s_own=0.49 max_ctrl=0.56 best_same_video=0.7060463925496128 |
| `video_0047$_$0040` | train | I5 | I5 s_own=0.50 max_ctrl=0.62 best_same_video=0.7227904673572174 |
| `video_0051$_$0002` | train | I5 | I5 s_own=0.51 max_ctrl=0.69 best_same_video=0.7356128157621651 |
| `video_0051$_$0013` | train | I5 | I5 s_own=0.48 max_ctrl=0.53 best_same_video=0.7512167630026432 |
| `video_0051$_$0020` | valid | I5 | I5 s_own=0.40 max_ctrl=0.53 best_same_video=0.7680188481660805 |
| `video_0054$_$0035` | train | I5 | I5 s_own=0.50 max_ctrl=0.42 best_same_video=0.7509142047481777 |
| `video_0054$_$0036` | test | I5 | I5 s_own=0.46 max_ctrl=0.39 best_same_video=0.7997678969029268 |
| `video_0054$_$0085` | valid | I5 | I5 s_own=0.55 max_ctrl=0.55 best_same_video=0.7691411872349683 |
| `video_0056$_$0019` | train | I6 | I6 recall_own=0.2727272727272727 best_other=0.60 (video_0034$_$0001) |
| `video_0056$_$0067` | train | I5 | I5 s_own=0.56 max_ctrl=0.56 best_same_video=0.7698057084951094 |
| `video_0056$_$0069` | valid | I5 | I5 s_own=0.44 max_ctrl=0.55 best_same_video=0.7182980584983738 |
| `video_0056$_$0086` | train | I5 | I5 s_own=0.43 max_ctrl=0.34 best_same_video=0.7105367769847643 |
| `video_0060$_$0004` | train | I6 | I6 recall_own=0.5 best_other=0.80 (video_0059$_$0002) |
| `video_0060$_$0024` | train | I5 | I5 s_own=0.53 max_ctrl=0.53 best_same_video=0.7443046745823869 |

## Random inspection (30 samples, 10 per split, `default_rng(0)`)

| Sample | Split | T / A / V | I1 | I2 | I3 | I4 | I5 | I6 | I7 | I8 | ASR recall | Alignment |
|---|---|---|---|---|---|---|---|---|---|---|---:|---|
| `video_0002$_$0001` | train | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.81 | aligned |
| `video_0006$_$0007` | train | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 1.00 | aligned |
| `video_0009$_$0034` | train | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.94 | aligned |
| `video_0016$_$0001` | train | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 1.00 | aligned |
| `video_0024$_$0003` | train | present / present / present | OK | OK | OK | OK | SUSPECT | OK | OK | OK | 0.91 | SUSPECT |
| `video_0024$_$0095` | train | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 1.00 | aligned |
| `video_0038$_$0017` | train | present / present / present | OK | OK | OK | OK | SUSPECT | OK | OK | OK | 0.93 | SUSPECT |
| `video_0045$_$0056` | train | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.87 | aligned |
| `video_0054$_$0002` | train | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.82 | aligned |
| `video_0054$_$0077` | train | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.59 | aligned |
| `video_0001$_$0021` | valid | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.79 | aligned |
| `video_0005$_$0003` | valid | present / present / degenerate | OK | OK | OK | OK | OK | OK | OK | OK | 1.00 | aligned |
| `video_0023$_$0022` | valid | present / present / degenerate | OK | OK | OK | OK | OK | OK | OK | OK | 0.87 | aligned |
| `video_0027$_$0002` | valid | present / present / present | OK | OK | OK | OK | OK | ASR-INCONCLUSIVE | OK | OK | 0.38 | aligned |
| `video_0039$_$0004` | valid | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.50 | aligned |
| `video_0045$_$0098` | valid | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 1.00 | aligned |
| `video_0048$_$0032` | valid | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.89 | aligned |
| `video_0051$_$0059` | valid | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.89 | aligned |
| `video_0054$_$0025` | valid | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.88 | aligned |
| `video_0055$_$0010` | valid | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.86 | aligned |
| `video_0001$_$0009` | test | present / present / degenerate | OK | OK | OK | OK | OK | OK | OK | OK | 0.82 | aligned |
| `video_0001$_$0017` | test | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.50 | aligned |
| `video_0002$_$0025` | test | present / present / degenerate | OK | OK | OK | OK | SUSPECT | OK | OK | OK | 0.91 | SUSPECT |
| `video_0012$_$0011` | test | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.92 | aligned |
| `video_0030$_$0004` | test | present / present / present | OK | OK | OK | OK | OK | ASR-INCONCLUSIVE | OK | OK | 0.00 | aligned |
| `video_0032$_$0002` | test | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.72 | aligned |
| `video_0037$_$0015` | test | present / present / present | OK | OK | OK | OK | OK | ASR-INCONCLUSIVE | OK | OK | 0.00 | aligned |
| `video_0041$_$0021` | test | present / present / present | OK | OK | OK | OK | OK | ASR-INCONCLUSIVE | OK | OK | 0.42 | aligned |
| `video_0046$_$0055` | test | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.81 | aligned |
| `video_0047$_$0028` | test | present / present / present | OK | OK | OK | OK | OK | OK | OK | OK | 0.67 | aligned |

Transcripts, ASR output and frame contact sheets for these samples are in the git-ignored cache `data/processed/p02_verify_alignment/` (dataset content, not redistributed); see `inspection.csv` for the IDs.

## Files

- `alignment.json` — outcome, counts, statistics, I8 groups, SUSPECT/ERROR lists
- `sample_checks.csv` — per sample: every check status and statistic (no transcript or ASR text)
- `inspection.csv` — the 30 inspected samples
