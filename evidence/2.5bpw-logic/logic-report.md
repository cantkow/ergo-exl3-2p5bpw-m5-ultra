# Logic Assessment Findings: ergo-exl3-2p5bpw-m5-ultra

- Model: `amazon-ergo`
- Recorded: `2026-12-08 19:10:20 UTC`
- **Thinking Off** (`max_tokens=4096`): **7/10** (70.0%) | 18.6 tok/s | 1716 completion tokens | 92.5 s sum | 0 cut
- **Thinking On** (`max_tokens=50176`): **10/10** (100.0%) | 15.5 tok/s | 6369 completion tokens | 16,360 reasoning chars | 411.9 s sum | 0 cut | 0 leaks

| # | ID | Category | Want | Thinking Off | Thinking On | Delta |
|---:|---|---|---|---|---|---|
| 1 | `river-capacity` | Premise faithfulness (anti-memorization) | `3` | **FAIL** (`5`, 2.7 tok/s, 1.845s, 5 tok) | **PASS** (`3`, 15.4 tok/s, 45.11s, 693 tok, 2405c think) | +thinking fixed |
| 2 | `syllogism` | Formal quantifier and syllogistic logic | `C` | **PASS** (`C`, 8.4 tok/s, 3.793s, 32 tok) | **PASS** (`C`, 15.6 tok/s, 25.607s, 400 tok, 1397c think) | both pass |
| 3 | `knights-knaves` | Self-referential truth-table deduction | `Bob` | **PASS** (`Bob`, 12.8 tok/s, 8.928s, 114 tok) | **PASS** (`Bob`, 15.1 tok/s, 46.189s, 697 tok, 2047c think) | both pass |
| 4 | `scheduling-csp` | Constraint satisfaction and ordering | `Delta` | **FAIL** (`Gamma`, 3.5 tok/s, 1.153s, 4 tok) | **PASS** (`Delta`, 15.1 tok/s, 29.719s, 448 tok, 1198c think) | +thinking fixed |
| 5 | `bayes-base-rate` | Conditional probability (base-rate Bayes) | `25` | **PASS** (`25`, 15.3 tok/s, 8.05s, 123 tok) | **PASS** (`25`, 14.3 tok/s, 23.433s, 336 tok, 734c think) | both pass |
| 6 | `state-tracking` | Sequential state tracking and mutation | `23` | **PASS** (`23`, 18.6 tok/s, 18.577s, 345 tok) | **PASS** (`23`, 16.1 tok/s, 28.35s, 457 tok, 880c think) | both pass |
| 7 | `code-trace` | Algorithmic control-flow simulation | `68` | **PASS** (`68`, 15.7 tok/s, 13.724s, 215 tok) | **PASS** (`68`, 16.7 tok/s, 54.903s, 918 tok, 1817c think) | both pass |
| 8 | `adversarial-pigeonhole` | Adversarial worst-case combinatorics | `21` | **FAIL** (`17`, 5.2 tok/s, 1.161s, 6 tok) | **PASS** (`21`, 14.8 tok/s, 101.264s, 1498 tok, 4167c think) | +thinking fixed |
| 9 | `modular-crt` | Modular arithmetic (staggered schedules) | `58` | **PASS** (`58`, 26.7 tok/s, 30.32s, 809 tok) | **PASS** (`58`, 15.0 tok/s, 48.054s, 723 tok, 1361c think) | both pass |
| 10 | `dedup-invariant` | Non-linear ratio conservation invariant | `100` | **PASS** (`100`, 12.7 tok/s, 4.951s, 63 tok) | **PASS** (`100`, 21.4 tok/s, 9.301s, 199 tok, 354c think) | both pass |

- Full thinking-off transcript: `logic-off.transcript.md` (raw JSON: `logic-off.json`)
- Full thinking-on transcript (including full `reasoning_content`): `logic-thinking.transcript.md` (raw JSON: `logic-thinking.json`)
