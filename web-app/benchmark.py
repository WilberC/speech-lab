"""Run the Speech Lab benchmark on the fixed FLEURS-R sample set.

STT: Needle / Whistle transcribes each clip with its language selected
explicitly; the transcript is scored against the reference (WER, CER).
TTS: Kokoro speaks each reference transcript; the generated audio is
transcribed back by Whistle and scored against the same text (round-trip
WER, an automatic intelligibility proxy, not a listening test).

Each input runs once as an untimed warm-up and then --runs timed times; the
median elapsed time is reported. Raw results go to results/ (not committed).

Whistle's native engine runs on the CPU in every mode; --cpu hides CUDA from
PyTorch so Kokoro also runs on the CPU.

    uv run python benchmark.py [--runs 3] [--cpu]
"""

import argparse
import json
import os
import platform
import statistics
import time
import wave
from datetime import date
from pathlib import Path

from benchmark_metrics import cer, wer

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
RESULTS = Path(__file__).resolve().parent / "results"
LANGUAGES = {
    "en": {"prefix": "fleurs-enus", "kokoro": "English (US)", "voice": "af_heart"},
    "es": {"prefix": "fleurs-es419", "kokoro": "Español latinoamericano", "voice": "ef_dora"},
}


def clip_seconds(path: Path) -> float:
    with wave.open(str(path)) as clip:
        return clip.getnframes() / clip.getframerate()


def timed(runs: int, call):
    call()  # untimed warm-up: model load and first-call caches
    elapsed, result = [], None
    for _ in range(runs):
        start = time.perf_counter()
        result = call()
        elapsed.append(time.perf_counter() - start)
    return statistics.median(elapsed), result


def run_stt(runs: int) -> list[dict]:
    import needle

    rows = []
    for language, spec in LANGUAGES.items():
        for audio in sorted((SAMPLES / "audio").glob(f"{spec['prefix']}-*.wav")):
            reference = (SAMPLES / "transcripts" / f"{audio.stem}.txt").read_text().strip()
            seconds, result = timed(runs, lambda: needle.transcribe(str(audio), language=language))
            duration = clip_seconds(audio)
            rows.append({
                "sample": audio.stem, "language": language, "audio_s": duration,
                "elapsed_s": seconds, "rtf": seconds / duration,
                "wer": wer(reference, result["text"]), "cer": cer(reference, result["text"]),
                "reference": reference, "hypothesis": result["text"],
            })
    return rows


def run_tts(runs: int) -> list[dict]:
    import needle
    import numpy as np
    import soxr

    from providers.kokoro.adapter import generate

    rows = []
    for language, spec in LANGUAGES.items():
        for transcript in sorted((SAMPLES / "transcripts").glob(f"{spec['prefix']}-*.txt")):
            text = transcript.read_text().strip()
            seconds, (rate, audio) = timed(runs, lambda: generate(text, spec["kokoro"], spec["voice"]))
            duration = len(audio) / rate
            speech = soxr.resample(np.asarray(audio, dtype=np.float32), rate, 16_000)
            heard = needle.transcribe(speech, language=language)["text"]
            rows.append({
                "sample": transcript.stem, "language": language, "voice": spec["voice"],
                "audio_s": duration, "elapsed_s": seconds, "rtf": seconds / duration,
                "roundtrip_wer": wer(text, heard), "roundtrip_cer": cer(text, heard),
                "reference": text, "hypothesis": heard,
            })
    return rows


def summary(rows: list[dict], keys: list[str]) -> dict:
    out = {}
    for language in LANGUAGES:
        subset = [row for row in rows if row["language"] == language]
        audio = sum(row["audio_s"] for row in subset)
        elapsed = sum(row["elapsed_s"] for row in subset)
        out[language] = {
            "clips": len(subset), "audio_s": round(audio, 2), "elapsed_s": round(elapsed, 3),
            "rtf": round(elapsed / audio, 4),
            **{key: round(statistics.mean(row[key] for row in subset), 4) for key in keys},
        }
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=3, help="timed runs per input (median is kept)")
    parser.add_argument("--cpu", action="store_true", help="hide CUDA so Kokoro also runs on the CPU")
    args = parser.parse_args()
    if args.cpu:
        os.environ["CUDA_VISIBLE_DEVICES"] = ""  # must be set before torch is imported

    import torch

    kokoro_device = "cuda" if torch.cuda.is_available() else "cpu"
    environment = {
        "date": date.today().isoformat(), "runs": args.runs, "python": platform.python_version(),
        "torch": torch.__version__, "torch_threads": torch.get_num_threads(),
        "kokoro_device": kokoro_device, "whistle_device": "cpu",
        "gpu": torch.cuda.get_device_name(0) if kokoro_device == "cuda" else None,
        "cpu": platform.processor() or platform.machine(),
    }
    stt, tts = run_stt(args.runs), run_tts(args.runs)
    report = {
        "environment": environment,
        "stt": {"summary": summary(stt, ["wer", "cer"]), "rows": stt},
        "tts": {"summary": summary(tts, ["roundtrip_wer", "roundtrip_cer"]), "rows": tts},
    }
    RESULTS.mkdir(exist_ok=True)
    target = RESULTS / f"benchmark-{environment['date']}-kokoro-{kokoro_device}.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({key: report[key]["summary"] for key in ("stt", "tts")}, indent=2))
    print(f"Raw results: {target}")


if __name__ == "__main__":
    main()
