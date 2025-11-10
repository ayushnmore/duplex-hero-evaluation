#!/usr/bin/env python3
"""
End-to-end runner that executes the ASR and evaluation utilities bundled with
Full-Duplex-Bench and prints a concise metric report.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, Tuple

METRIC_PATTERNS = {
    "JSD (Timing Similarity)": re.compile(r"JSD\s*-\s*Mean:\s*([\d.]+)\s*±\s*([\d.]+)"),
    "TOR (Takeover Rate)": re.compile(r"TOR\s*-\s*Mean:\s*([\d.]+)\s*±\s*([\d.]+)"),
    "Frequency (per sec)": re.compile(r"Frequency\s*-\s*Mean:\s*([\d.]+)\s*±\s*([\d.]+)"),
}


def validate_processed_dir(data_dir: Path) -> Iterable[Path]:
    """Ensure each numbered folder contains output.wav prior to evaluation."""
    if not data_dir.exists():
        raise FileNotFoundError(f"Processed data directory not found: {data_dir}")

    sample_dirs = sorted(item for item in data_dir.iterdir() if item.is_dir())
    if not sample_dirs:
        raise RuntimeError(f"No numbered subdirectories found inside {data_dir}")

    missing = [sample for sample in sample_dirs if not (sample / "output.wav").exists()]
    if missing:
        formatted = "\n".join(f" - {folder}" for folder in missing)
        raise RuntimeError(f"The following folders miss output.wav:\n{formatted}")

    return sample_dirs


def run_command(command: Iterable[str], step_name: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """Run a subprocess while echoing its output for easier debugging."""
    printable_cmd = " ".join(command)
    print(f"\n[{step_name}] $ {printable_cmd}")
    completed = subprocess.run(
        list(command),
        capture_output=True,
        text=True,
        cwd=str(cwd) if cwd else None,
        check=False,
    )

    if completed.stdout:
        print(completed.stdout.strip())
    if completed.returncode != 0:
        if completed.stderr:
            print(completed.stderr.strip())
        raise RuntimeError(f"{step_name} failed with exit code {completed.returncode}")
    return completed


def extract_metrics(raw_output: str) -> Dict[str, Tuple[float, float]]:
    """Return mean/std pairs for each metric discovered in the evaluator output."""
    results: Dict[str, Tuple[float, float]] = {}
    for metric_name, pattern in METRIC_PATTERNS.items():
        match = pattern.search(raw_output)
        if match:
            mean, std = (float(match.group(1)), float(match.group(2)))
            results[metric_name] = (mean, std)
    return results


def run_evaluation(data_dir: str, fdb_path: str) -> None:
    processed_path = Path(data_dir).expanduser().resolve()
    repository_path = Path(fdb_path).expanduser().resolve()

    validate_processed_dir(processed_path)

    asr_script = repository_path / "get_transcript" / "asr.py"
    eval_script = repository_path / "evaluation" / "eval_backchannel.py"

    if not asr_script.exists():
        raise FileNotFoundError(f"ASR script not found: {asr_script}")
    if not eval_script.exists():
        raise FileNotFoundError(f"Evaluation script not found: {eval_script}")

    print(f"=== Full-Duplex-Bench Evaluation ===")
    print(f"Data directory : {processed_path}")
    print(f"FDB repository : {repository_path}")

    # Phase 1: ASR
    run_command(
        [sys.executable, str(asr_script), "--root_dir", str(processed_path)],
        step_name="ASR",
        cwd=repository_path,
    )

    # Phase 2: Evaluation
    eval_result = run_command(
        [sys.executable, str(eval_script), "--root_dir", str(processed_path)],
        step_name="Evaluation",
        cwd=repository_path,
    )

    # Summary
    print("\n=== FINAL REPORT ===")
    metrics = extract_metrics(eval_result.stdout or "")
    if metrics:
        for metric_name, (mean, std) in metrics.items():
            direction = "lower is better" if "JSD" in metric_name or "TOR" in metric_name else ""
            print(f"{metric_name}: {mean:.4f} ± {std:.4f} {direction}".rstrip())
    else:
        print(
            "Could not parse summary metrics from evaluator output. "
            "Please inspect the logs above."
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run ASR + backchannel evaluation using Full-Duplex-Bench utilities."
    )
    parser.add_argument(
        "--data_dir",
        required=True,
        help="Path to the processed data folder produced by prepare_data.py.",
    )
    parser.add_argument(
        "--fdb_path",
        required=True,
        help="Path to the local clone of the Full-Duplex-Bench repository.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_evaluation(args.data_dir, args.fdb_path)


if __name__ == "__main__":
    main()
