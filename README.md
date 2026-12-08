# Amazon Ergo (1.1T / 55B Active) - Single 512 GB Apple M5 Ultra Recipe (EXL3 2.5 bpw + 5.0 bpw Dense, 512K Context)

Serve official **Amazon Ergo** (`ErgoForCausalLM`, 1.1T total / 55B active, 64 layers, 256 routed experts + shared expert, **524,288-token context x 2 concurrent streams**) on a **single 512 GB Apple M5 Ultra Mac Studio** with **0.00 MB swap** using TensorFold's native Metal 4 engine (`zig/src/families/ergo/`).

- **Checkpoint (Hugging Face):** **[`BobClawblaw/Ergo-EXL3-2.5bpw-dense5bpw-mul1`](https://huggingface.co/BobClawblaw/Ergo-EXL3-2.5bpw-dense5bpw-mul1)** - Hessian-calibrated EXL3 **`mul1` 2.5 bpw** routed MoE experts (layers `1..63`) + **`mul1` 5.0 bpw** dense weights (`wqkv`, `wo`, L0 dense MLP, shared FFN) + on-load **`Q8/64` `lm_head`** (`TF_ERGO_DENSE_QUANT=q8_64`, **`340 GiB`** on disk across 65 shards; **`439.0 GB`** resident including `Ergo-dspark`, 2x 512K BF16 KV caches, and **16 GiB prompt cache**; **`12-13%` free RAM**, **`0.00M` swap**)
- **Speculative Drafter (Hugging Face):** **[`Amazon-FMR/Ergo-dspark`](https://huggingface.co/Amazon-FMR/Ergo-dspark)** (`6.48 GB` BF16 -> `2.94 GiB` Q4/64 at load time)
- **Source BF16 Weights:** [`Amazon-FMR/Ergo-bf16`](https://huggingface.co/Amazon-FMR/Ergo-bf16) (`2.06 TiB`)
- **Live Harness Dossiers:** [Logic Run `20261208-130554-logic`](https://bobclawblaw.github.io/recipe-harness/target/ergo-exl3-2p5bpw-m5-ultra/20261208-130554-logic/) | [Speed Run `20261208-131437-speed`](https://bobclawblaw.github.io/recipe-harness/target/ergo-exl3-2p5bpw-m5-ultra/20261208-131437-speed/) | [10-Question Logic Gate](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/)
- **2x M5 Ultra Sister Recipe (4.0 bpw `mcg`, 1M Context):** [`BobClawblaw/ergo-exl3-2x-m5-ultra`](https://github.com/BobClawblaw/ergo-exl3-2x-m5-ultra)

## Highlights

- **Single-Mac Native Metal 4 Engine ([`BobClawblaw/TensorFold`](https://github.com/BobClawblaw/TensorFold) `ergo-metal-showcase` @ `a4462edbd`):**
  - **100+ TFLOPS Prefill Stack:**
    - **SLC-tiled Dense EXL3 Dequant + Pure NAX `64x128` GEMM** (`ergo_exl3_dense_*_deq` + `ergo_exl3_dense_nax_64x128`, 4SG 2D-swizzled `dynamic_length_v<int>`, ~115-130 TFLOPS across `wqkv`, `wo`, L0 dense MLP, and all 63 `shared_up`/`shared_down` layers).
    - **4SG CSR-Sorted Cooperative Routed MoE Prefill** (`ergo_exl3_*_pf64`, `8 KiB` TG memory) for `rows > 800` paired with `ergo_exl3_*_prefill` for `rows <= 800` (+38% faster at short prompts `p255..p640`).
    - **Direct-Device Metal 4 FlashAttention-2 Prefill** (`ergo_flash_attn_prefill_m4`, `BQ=32 × BKV=128`, 16 KiB union, ring-wrap safe for local sliding-window layers + direct-device for global layers).
    - **Single-Pass `8,192`-Row Scratch** on single-Mac (`world == 1`), avoiding half-batch MoE weight re-reads on prompts up to `8,192` tokens (**`762.6 tok/s`** at `p5596`, **`808.9 tok/s`** at `p8011`).
  - **Low-Latency Single-Mac Decode Stack (`width 1 = 45.5 ms`, `width 8 = 102.6 ms`):**
    - **Compact-TG `SK=8` EXL3 Decode** (`m1`/`m4`/`m8`/`m16`: Direct-L1 0-ULP FMA for sub-4bpw routed MoE, double-buffered `uint4` TG-SRAM + deferred-FMA for 5.0 bpw dense).
    - **Fused Decode Attention + `wo` Input Rotation** (`ergo_flash_attn_wo_rot` and `ergo_flash_attn_reduce_wo_rot`, eliminating 64 kernel launches, 64 barriers, and `attn_out_bf16` round-trips per step).
    - **Parallel Zero-Barrier Router + CSR Grouping** (`ergo_router_group`, 1 simdgroup per row + 256-thread parallel prefix sum, cutting router+group latency from `2.14 ms` → `~0.15 ms`).
    - **Fused Single-Mac MoE Combine + Shared `rotate_out` + Spherical Residual + Next-Layer `wqkv` Pre-Rotation** (`ergo_exl3_combine_res_single` with 1-barrier double-buffered reductions) and concurrent command-buffer encoding across all 64 layers.
- **Lossless Speculative Drafting ([`Amazon-FMR/Ergo-dspark`](https://huggingface.co/Amazon-FMR/Ergo-dspark)):**
  - Unsharded Q4/64 affine 5-layer Qwen3 drafter (`2.94 GiB`, `block_size = 8`, 5 residual taps `[1, 16, 31, 46, 61]`, Q8 Markov tree head, `4.7-5.8 ms` per draft) delivering **`26.6-35.8 tok/s`** (`c=1`) and **`32.2-35.0 agg tok/s`** (`c=2`) with **4/4 EXACT** greedy parity.
- **Upcoming Engine Upgrade (`ergo-metal-showcase` @ `6f9c4c2ce3`, pending live re-benchmark):**
  - `recipe.toml` stays pinned to verified `a4462edbd` until the next uncontended `recipe-harness` run completes. `6f9c4c2ce3` adds direct register-NAX `Q4`/`Q8` small-M kernels (`ergo_q4_small_m4`, `ergo_q8_small_m4`), exact odd-row `2c` loops, `float4` argmax, single-CB decode across all 64 layers, and `max_seq > 512` split-K gating.

## Hardware Requirements

- **1× Apple M5 Ultra Mac Studio (512 GB unified memory)** running macOS with Metal 4 support.
- **Raise the macOS wired GPU memory ceiling** to at least `471040` MiB (460 GiB; `491520` / 480 GiB tested):
  ```bash
  sudo sysctl iogpu.wired_limit_mb=491520
  ```
- **Keep displays awake on headless Macs:** `python3 -m mac up` wraps the server with `caffeinate -d -i -u` to prevent macOS IOGPU idle throttling.
- **~360 GiB free NVMe** for the EXL3 2.5 bpw + 5.0 bpw dense checkpoint (`340 GiB`) + `Ergo-dspark` (`6.5 GiB`).

## Quick Start

1. Copy `local.example.toml` to `local.toml` and set your local checkpoint and TensorFold checkout paths:
   ```bash
   cp local.example.toml local.toml
   ```
2. Validate configuration and inspect the generated launch command:
   ```bash
   python3 -m mac validate
   ```
3. Build `tensorfold-native` (`ReleaseFast`, `-Dcpu=native`):
   ```bash
   python3 -m mac build
   ```
4. Launch the single-Mac 512K-context server (`TF_ERGO_DENSE_QUANT=q8_64` is enabled by default in `recipe.toml`) and test chat:
   ```bash
   python3 -m mac up
   python3 -m mac status
   python3 -m mac chat "Explain how EXL3 trellis quantization packs 2.5 bpw weights."
   python3 -m mac down
   ```

## Profiles & Environment Overrides

- `serve.profile = "chat"` (default): enables `Amazon-FMR/Ergo-dspark` speculative drafting.
- `serve.profile = "reference"` or `DRAFTS=0`: disables drafting (`--no-drafts`) for undrafted reference runs.
- `THINKING=0`: disables Ergo reasoning by default (`--no-thinking`). Per-request toggle works via `chat_template_kwargs: {"enable_thinking": false}`, `reasoning_effort: "none"`, or `reasoning: {"enabled": false}`.
- `CONTEXT=524288` (default), `PARALLEL=2`, `PROMPT_CACHE_GIB=16`: fits in `439.0 GB` with `12-13%` free RAM and `0.00M` swap on a 512 GB M5 Ultra.
- `TF_ERGO_DENSE_QUANT=q8_64` (default): quantizes the BF16 `lm_head` to Q8/64 at load time (all transformer dense projections remain native EXL3 5.0 bpw `mul1`).

## Verification & Qualification

Run recipe unit tests:
```bash
python3 -m unittest discover -s tests -v
```

### Held-Out EXL3 2.5 bpw + 5.0 bpw Dense Quality Gate

Exact 262,144-vocab FP64 held-out evaluation against `Amazon-FMR/Ergo-bf16` Gold (`65,472` strictly disjoint tokens, [`evidence/eval_report.json`](evidence/eval_report.json)):

| Checkpoint | Size on Disk | Overall KL | Top-1 Agree | Top-5 Agree | PPL (Gold `5.5435`) | ΔPPL | Report |
|---|---:|---:|---:|---:|---:|---:|---|
| **EXL3 `mul1` 2.5 bpw + 5.0 bpw dense** | `340 GiB` | **`0.03019`** | **`93.25%`** | **`99.80%`** | `5.6338` | `+1.63%` | [`eval_report.json`](evidence/eval_report.json) |

### Engineering Progression (`b3467f627` → `a4462edbd`)

| Run | Engine Commit | Decode `width 1` / Undrafted | Ruler `c=1` Drafted (`prose / code / struct / list`) | Ruler `c=2` Agg | Cold Prefill (`p255` / `p5576` / `p8011`) | Logic (Think On) / Struct / Tools / Parity |
|---|---|---:|---|---|---|---|
| Baseline (`20261208-095610` + `100001`) | `b3467f627` | `48.8 ms` (`20.0 tok/s`) | `23.4 / 32.2 / 33.7 / 25.4 tok/s` | `28.4-31.7 tok/s` | `180 / 523 / ~523 tok/s` | `10/10` / `18/18` / `5/5` / `4/4` |
| **[`20261208-130554-logic`](https://bobclawblaw.github.io/recipe-harness/target/ergo-exl3-2p5bpw-m5-ultra/20261208-130554-logic/) + [`20261208-131437-speed`](https://bobclawblaw.github.io/recipe-harness/target/ergo-exl3-2p5bpw-m5-ultra/20261208-131437-speed/)** | **`a4462edbd`** | **`45.5 ms` (`21.3 tok/s`)** | **`26.6 / 35.2 / 35.8 / 31.7 tok/s`** | **`32.2-35.0 tok/s`** | **`224 / 699-763 / 808.9 tok/s`** | **`10/10` / `18/18` / `5/5` / `4/4 EXACT`** |

### Single-Pass Prefill Scaling (`a4462edbd`, Cold Prompt, `enable_thinking=false`)

| Prompt Tokens | Cold TTFT | Prefill Throughput |
|---:|---:|---:|
| `259` | `1.155 s` | `224.2 tok/s` |
| `412` | `1.249 s` | `329.8 tok/s` |
| `2,261` | `3.613 s` | `625.8 tok/s` |
| `4,561` | `6.124 s` | `744.8 tok/s` |
| `5,596` | `7.338 s` | `762.6 tok/s` |
| `8,011` | `9.903 s` | **`808.9 tok/s`** |

## Official `recipe-harness` Qualification (`a4462edbd`)

Scrubbed evidence bundles exported under [`evidence/2.5bpw-speed/`](evidence/2.5bpw-speed/) and [`evidence/2.5bpw-logic/`](evidence/2.5bpw-logic/).

### Speed Plan (`20261208-131437-speed`, [`evidence/2.5bpw-speed/`](evidence/2.5bpw-speed/))

#### `ruler-fresh`
| Users | prose | code | structured | list | first token |
|---:|---:|---:|---:|---:|---:|
| 1 | 26.6 | 35.2 | 35.8 | 31.7 | 0.14-0.43 s |
| 2 | 32.2 | 33.3 | 32.7 | 35.0 | 0.21-0.71 s |

#### `ruler-after`
| Users | prose | code | structured | list | first token |
|---:|---:|---:|---:|---:|---:|
| 1 | 25.3 | 32.2 | 31.2 | 30.1 | 0.15-0.47 s |

#### `turns` & `memory`
| Check | Result |
|---|---|
| `turns` | `resumed == again: True`; cached `5,491 / 5,575` tokens; TTFT resumed **`0.503 s`** vs cold `7.976 s` |
| `memory-idle` / `memory-busy` | `13%` / `12%` system-wide memory free, **`0.00M` swap** (`2× 512K` context + `16 GiB` prompt cache + `Ergo-dspark`) |

### 10-question logic gate (Thinking Off vs Thinking On)

Live interactive results (side-by-side Before/After replies and full Chain of Thought): [10-Question Logic Gate](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/) | [Run `20261208-130554-logic` Dossier](https://bobclawblaw.github.io/recipe-harness/target/ergo-exl3-2p5bpw-m5-ultra/20261208-130554-logic/)

- **Thinking Off** (`max_tokens=4,096`): **7/10 (70.0%)** | **18.6 tok/s** | 1,716 completion tokens | 92.5s total | 0 truncated
- **Thinking On** (`max_tokens=50,176`): **10/10 (100.0%)** | **15.5 tok/s** | 6,369 completion tokens | 16,360 reasoning chars | 411.9s total | 0 truncated | 0 `<think>` leaks

| # | Question | Dimension | Ground Truth | Thinking Off | Thinking On | Delta | Trace |
|---:|---|---|---:|---|---|---|---|
| 1 | `river-capacity` | Premise faithfulness (anti-memorization) | `3` | **FAIL** (`5`, 2.7 tok/s, 1.84s, 5 tok) | **PASS** (`3`, 15.4 tok/s, 45.11s, 693 tok, 2,405c think) | **+thinking fixed** | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/river-capacity/) |
| 2 | `syllogism` | Formal quantifier and syllogistic logic | `C` | **PASS** (`C`, 8.4 tok/s, 3.79s, 32 tok) | **PASS** (`C`, 15.6 tok/s, 25.61s, 400 tok, 1,397c think) | both pass | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/syllogism/) |
| 3 | `knights-knaves` | Self-referential truth-table deduction | `Bob` | **PASS** (`Bob`, 12.8 tok/s, 8.93s, 114 tok) | **PASS** (`Bob`, 15.1 tok/s, 46.19s, 697 tok, 2,047c think) | both pass | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/knights-knaves/) |
| 4 | `scheduling-csp` | Constraint satisfaction and ordering | `Delta` | **FAIL** (`Gamma`, 3.5 tok/s, 1.15s, 4 tok) | **PASS** (`Delta`, 15.1 tok/s, 29.72s, 448 tok, 1,198c think) | **+thinking fixed** | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/scheduling-csp/) |
| 5 | `bayes-base-rate` | Conditional probability (base-rate Bayes) | `25` | **PASS** (`25`, 15.3 tok/s, 8.05s, 123 tok) | **PASS** (`25`, 14.3 tok/s, 23.43s, 336 tok, 734c think) | both pass | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/bayes-base-rate/) |
| 6 | `state-tracking` | Sequential state tracking and mutation | `23` | **PASS** (`23`, 18.6 tok/s, 18.58s, 345 tok) | **PASS** (`23`, 16.1 tok/s, 28.35s, 457 tok, 880c think) | both pass | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/state-tracking/) |
| 7 | `code-trace` | Algorithmic control-flow simulation | `68` | **PASS** (`68`, 15.7 tok/s, 13.72s, 215 tok) | **PASS** (`68`, 16.7 tok/s, 54.90s, 918 tok, 1,817c think) | both pass | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/code-trace/) |
| 8 | `adversarial-pigeonhole` | Adversarial worst-case combinatorics | `21` | **FAIL** (`17`, 5.2 tok/s, 1.16s, 6 tok) | **PASS** (`21`, 14.8 tok/s, 101.26s, 1,498 tok, 4,167c think) | **+thinking fixed** | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/adversarial-pigeonhole/) |
| 9 | `modular-crt` | Modular arithmetic (staggered schedules) | `58` | **PASS** (`58`, 26.7 tok/s, 30.32s, 809 tok) | **PASS** (`58`, 15.0 tok/s, 48.05s, 723 tok, 1,361c think) | both pass | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/modular-crt/) |
| 10 | `dedup-invariant` | Non-linear ratio conservation invariant | `100` | **PASS** (`100`, 12.7 tok/s, 4.95s, 63 tok) | **PASS** (`100`, 21.4 tok/s, 9.30s, 199 tok, 354c think) | both pass | [Before/After](https://bobclawblaw.github.io/recipe-harness/logic/ergo-exl3-2p5bpw-m5-ultra/dedup-invariant/) |

### Speculative Decoding (`drafted` vs `undrafted`)

- **Speculative Decoding**: Drafted **29.3 tok/s** vs Undrafted **21.3 tok/s** (**1.38x** speedup) | Greedy parity **4/4** exact | Engine **2.40 tok/round**, 54% accepted

| Domain | Drafted (tok/s) | Undrafted (tok/s) | Speedup | TTFT | Parity (SHA) |
|---|---:|---:|---:|---:|---|
| `prose` | 25.1 | 21.3 | **1.18x** | 0.49s | **EXACT** (`197080c11444`) |
| `code` | 33.2 | 21.3 | **1.56x** | 0.62s | **EXACT** (`bf5a3c9be1ad`) |
| `structured` | 32.0 | 21.3 | **1.50x** | 0.74s | **EXACT** (`6e7c100b3ba9`) |
| `list` | 26.8 | 21.3 | **1.26x** | 0.74s | **EXACT** (`e03cef332cbc`) |

### Checks

| Check | Result |
|---|---|
| `structured` | **18/18** obey, drafted == plain **12/12**; a bad regex → `400` |
| `tools` | **5/5** tool cases right |
| `vision` | Skipped: model advertises `capabilities.vision = false` (text-only) |
