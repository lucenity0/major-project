# Follow-up options for the supervisor (not run)

**Status: options only. Nothing here has been run, and nothing in the study has been changed.** The protocol forbids
changing the intervention after seeing test results (SR3), and redesign is the supervisor's decision (`CLAUDE.md`,
"Decision gates and hard stops"; problem statement §13: "revise the intervention or narrow the research claim"). The
study therefore reports every negative result as found, and the failures were diagnosed instead of fixed. See
`G5_why_mean_replacement_agrees_best.md` and `P15_how_to_read_the_inspection_result.md` in this folder.

If the supervisor wants a follow-up, each option would be:
- pre-registered (spec and success rule committed before running)
- labelled **exploratory**, because the CH-SIMS test set has already been seen
- reported next to the original results, never in place of them

| Problem | Option | What would change | Estimated time on the study laptop |
|---|---|---|---|
| RQ2: the inspection asks "same person?" (C4) | New inspection protocol for natural replacement ("a similar-looking/sounding stand-in with similar content?"), on a fresh sample, with two raters blind to the results | Inspection only | 2–4 days, mostly raters' time |
| RQ2: visual leakage (G3 FAIL) | Add the frozen cross-modal leakage probes to candidate selection (G3's own action: "improve candidate matching") | Candidate selection (v2) | about 1 day |
| RQ4: the corruption test only works for text | A second, pre-registered corruption that measurably degrades audio and visual | Corruption test only | about 1 day |
| RQ4 / RQ3: no better than a random real sample (CH-SIMS) | Average CMC over the k best candidates instead of one | Contribution estimate (v2) | about 1 day |
| Confirmation | Evaluate any v2 on data not yet seen, e.g. the new clips of CH-SIMS v2.0 if their unimodal labels allow it (to be checked) | New dataset | 4–7 days |

Each option needs the supervisor's explicit approval before anything is run.
