# Benchmark notes

Use this small log to keep measured comparisons with the repository. Keep audio, model output, and other generated artifacts out of Git; link only to stable sample IDs or external artifact locations when needed.

## Scope and disclaimer

Speech Lab is a personal hobby lab for learning and experimentation, not professional research. Benchmark results are informal and exploratory. A small sample set is not statistically representative, and results should not be treated as scientific conclusions, general model rankings, or production recommendations.

The starter set contains five short, fixed clips each for US English (`en_us`) and Latin American Spanish (`es_419`), with reference transcripts, selected from the test splits of [Google's FLEURS-R dataset](https://huggingface.co/datasets/google/fleurs-r), licensed CC BY 4.0. Only these ten clips are stored under `samples/`; the full corpus is not included. See [sample provenance and attribution](../samples/README.md). Use the same transcripts as fixed TTS prompts and their paired clips as STT inputs. The app intentionally supports only English and Spanish. This tiny set supports repeatable hobby experiments, not statistically robust conclusions.

## How to record a run

- Run the same input with the settings being compared; record language, provider/model, and any important decoding or voice settings.
- Record date, run count, and elapsed time. Prefer the median of three runs when practical; if only one run is available, report `n=1` and do not imply it is representative.
- For STT, add real-time factor (processing time divided by input audio duration) when available. For TTS, note generated audio duration or time-to-first-audio when available.
- Add a quality or cost measure only when it was actually measured. State the metric and units; note differences or limitations that make results non-comparable.
- Mark scenarios that have not been run as `pending`. Never fill in estimates as measurements.

## Method

`web-app/benchmark.py` runs every scenario below; scoring lives in
`web-app/benchmark_metrics.py` (unit-tested in `web-app/tests/test_metrics.py`).

- **STT:** Whistle transcribes each clip with its language selected explicitly
  (`en` or `es`; package defaults otherwise). The transcript is scored against
  the reference.
- **TTS:** Kokoro speaks each reference transcript (speed 1, 24 kHz). The audio
  is resampled to 16 kHz and transcribed back by Whistle; that transcript is
  scored against the input text (**round-trip WER**). This is an automatic
  intelligibility proxy, so its errors mix TTS and STT mistakes; it is not a
  listening test of naturalness.
- **WER / CER:** word and character edit distance over the reference length,
  after lowercasing and removing punctuation. Accents are kept, so a missing
  accent counts as an error; numbers are not normalized (`40,000` vs
  `forty thousand` counts as an error).
- **Timing:** each input runs once untimed (model load and warm-up), then three
  timed runs; the median is kept. Real-time factor (RTF) = processing time ÷
  audio duration (input audio for STT, generated audio for TTS), summed per
  language. Raw per-clip JSON is written to `web-app/results/` and is not
  committed.

- **Devices:** Whistle's native engine (`libneedle.so`, cactus-needle 3.3.1
  runtime) links no GPU library, so STT always runs on the CPU. Kokoro uses
  CUDA when PyTorch sees it; `--cpu` hides CUDA so it runs on the CPU too
  (PyTorch default of 12 threads on this machine).

Re-run with `cd web-app && uv run python benchmark.py --runs 3` (Kokoro on the
GPU) or add `--cpu` (everything on the CPU).

## Results

Run on 2026-11-26 · AMD Ryzen 9 5900X (12 cores) · NVIDIA GeForce RTX 3080 Ti
(driver 621.24, WSL2) · Python 3.13.14 · PyTorch 2.14.1+cu130 · kokoro 0.9.4 ·
cactus-needle 3.2.1 · n=3 timed runs per input (median). Two runs: Kokoro on the
GPU, and everything on the CPU (`--cpu`). Whistle is on the CPU in both.

| Date | Modality / scenario | Input | Provider / model | Settings (language, etc.) | Runs | Elapsed time | Extra metric (units) | Quality / cost | Notes |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- |
| 2026-11-26 | STT (CPU) | `fleurs-enus-01`–`05` (39.52 s of audio) | Cactus Needle / Whistle | English (`en`), explicit; package defaults | 3 | 2.119 s | RTF 0.054 | WER 3.5%, CER 3.1% | All errors in clip 01 (proper nouns, number spelled out). |
| 2026-11-26 | STT (CPU) | `fleurs-es419-01`–`05` (56.32 s of audio) | Cactus Needle / Whistle | Spanish (`es`), explicit; package defaults | 3 | 3.217 s | RTF 0.057 | WER 12.7%, CER 4.6% | Low CER vs WER: mostly single-letter slips; clip 04 is the hardest (WER 25%). |
| 2026-11-26 | TTS (round trip), Kokoro on GPU | transcripts `fleurs-enus-01`–`05` | Kokoro → Whistle | English (US), `af_heart`, speed 1, 24 kHz | 3 | 0.520 s for 34.42 s of audio | RTF 0.015 | round-trip WER 4.4%, CER 1.6% | Errors on proper nouns and homophones (`site`/`sight`). |
| 2026-11-26 | TTS (round trip), Kokoro on CPU | transcripts `fleurs-enus-01`–`05` | Kokoro → Whistle | English (US), `af_heart`, speed 1, 24 kHz | 3 | 5.445 s for 34.42 s of audio | RTF 0.158 | round-trip WER 7.7%, CER 2.4% | One extra slip: clip 05 heard as `do not to face`. |
| 2026-11-26 | TTS (round trip), Kokoro on GPU | transcripts `fleurs-es419-01`–`05` | Kokoro → Whistle | Spanish (Latin America), `ef_dora`, speed 1, 24 kHz | 3 | 0.551 s for 41.08 s of audio | RTF 0.013 | round-trip WER 4.6%, CER 1.2% | `humo` → `uno`, `T. Rex` read as letters. |
| 2026-11-26 | TTS (round trip), Kokoro on CPU | transcripts `fleurs-es419-01`–`05` | Kokoro → Whistle | Spanish (Latin America), `ef_dora`, speed 1, 24 kHz | 3 | 6.605 s for 41.08 s of audio | RTF 0.161 | round-trip WER 6.1%, CER 1.4% | Two extra one-word slips (`su` → `tu`, `personas` → `persona`). |

The CPU-only STT rows are identical to the STT rows of the GPU run (same
transcripts, RTF 0.053 EN / 0.055 ES), which confirms Whistle never used the
GPU; they are not repeated.

### Per-clip WER

| Sample | STT WER | TTS round-trip WER (GPU) | TTS round-trip WER (CPU) |
| --- | ---: | ---: | ---: |
| `fleurs-enus-01` | 17.4% | 8.7% | 8.7% |
| `fleurs-enus-02` | 0% | 0% | 0% |
| `fleurs-enus-03` | 0% | 0% | 0% |
| `fleurs-enus-04` | 0% | 4.8% | 4.8% |
| `fleurs-enus-05` | 0% | 8.3% | 25.0% |
| `fleurs-es419-01` | 4.0% | 0% | 0% |
| `fleurs-es419-02` | 10.3% | 6.9% | 10.3% |
| `fleurs-es419-03` | 0% | 3.8% | 7.7% |
| `fleurs-es419-04` | 25.0% | 8.3% | 8.3% |
| `fleurs-es419-05` | 24.0% | 4.0% | 4.0% |

### Reading the results

- **Spanish STT is the weak spot.** Whistle reaches 3.5% WER in English but
  12.7% in Spanish on these clips. Its CER stays at 4.6%, so most Spanish
  errors are near-misses inside a word (`disciplinada` → `disciplinaba`,
  `criatura` → `creatura`) plus a couple of collapsed phrases
  (`televisivas` → `telefíaf`, `humo blanco` → `un oblano`).
- **Kokoro output is highly intelligible in both languages.** Round-trip WER
  stays under 5%, and its residual errors are acronyms, proper nouns and
  homophones rather than garbled speech.
- **Both run far faster than real time, even without a GPU.** Whistle runs
  about 18–19× real time on the CPU. Kokoro runs 66–75× real time on the GPU
  and about 6× on the CPU: roughly 10× slower, still fast enough for
  interactive use on a 12-core desktop.
- **CPU and GPU Kokoro do not produce identical audio.** Different kernels
  give slightly different waveforms, and three clips came back with one extra
  misheard word on the CPU (round-trip WER 7.7% vs 4.4% EN, 6.1% vs 4.6% ES).
  With five clips per language this is within run-to-run noise of the metric,
  not evidence that CPU output is worse.
- **Limits:** ten clips, one voice per language, one GPU, a round-trip metric
  that depends on the STT model, and no number normalization. Treat it as a
  reproducible smoke benchmark, not a ranking.
