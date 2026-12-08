# Speculative Decoding Report: ergo-exl3-2p5bpw-m5-ultra (speculative)

- Model: `amazon-ergo`
- Summary: drafted 29.3 vs plain 21.3 tok/s (1.38x); greedy parity 4/4 exact; engine 2.40 tok/rnd, 54% accept, 81.8 ms/rnd
- Engine rounds: **2.398 tok/round** | drafts/round 2.564 | accepted 54.2% | 81.85 ms/round

| Domain | Drafted (tok/s) | Undrafted (tok/s) | Speedup | Drafted TTFT | Parity | SHA |
|---|---:|---:|---:|---:|---|---|
| `prose` | 25.1 | 21.3 | 1.18x | 0.491s | EXACT | `197080c11444` |
| `code` | 33.2 | 21.3 | 1.56x | 0.620s | EXACT | `bf5a3c9be1ad` |
| `structured` | 32.0 | 21.3 | 1.50x | 0.738s | EXACT | `6e7c100b3ba9` |
| `list` | 26.8 | 21.3 | 1.26x | 0.744s | EXACT | `e03cef332cbc` |
