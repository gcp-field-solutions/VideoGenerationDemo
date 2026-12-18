# New capability validation · 2026-12-18

Added `/veo`, reusing the existing workspace, durable job records, GCS assets and saved portfolio.

| Capability | Stage | Evidence |
| --- | --- | --- |
| Veo 3.1 and Fast | GA; retirement no earlier than 2027-05-04 | Real text-to-video requests completed for both models |
| Veo 3.1 Lite | Preview; no retirement date announced | Real text-to-video request completed |
| Synchronized audio, 4/6/8-second clips, output count, seed and negative prompt | Model-dependent | Real 4-second Fast output played in browser; request boundaries tested |
| First image, first/last frames, 1–3 asset references | Asset references unavailable on Lite; references require 8 seconds | Image ownership and payload contract tested; not every paid visual-input combination generated |
| Extend a saved Veo clip by 7 seconds | Veo workflow | Real 4-second clip extended to 11 seconds and played; original job survives process restart |
| Standard 4K; Fast/Lite up to 1080p | Model-dependent | Contract checks; no paid 4K generation claimed |

Each output can be downloaded or selected individually for extension. Status polling never resubmits generation. Ambiguous submissions retain the submission ID for recovery; ownership and durable task isolation use existing workspace controls. Existing Omni editing/upscaling remains a separate workflow; Veo outputs are not sent into Omni-only actions.

Local regression: 66 Python tests plus 136 subtests passed, including capability separation, owned image inputs, selected source video, idempotency and recovery after transient polling errors. The UI and README retain English, Japanese and Chinese. See `/models` for lifecycle and `/veo#guide` for official documentation links.
