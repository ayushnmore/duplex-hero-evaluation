#!/usr/bin/env python3
"""
Utility script to reshape raw audio dumps into the directory layout that
Full-Duplex-Bench expects for evaluation.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def prepare_data_for_evaluation(input_dir: str, output_dir: str) -> int:
    """Convert flat .wav files into numbered folders that contain output.wav."""
    input_path = Path(input_dir).expanduser().resolve()
    output_path = Path(output_dir).expanduser().resolve()

    if not input_path.exists():
        raise FileNotFoundError(f"Input directory not found: {input_path}")

    wav_files = sorted(
        file for file in input_path.iterdir() if file.is_file() and file.suffix.lower() == ".wav"
    )
    if not wav_files:
        raise FileNotFoundError(f"No .wav files found in {input_path}")

    output_path.mkdir(parents=True, exist_ok=True)

    for index, wav_file in enumerate(wav_files, start=1):
        sample_dir = output_path / str(index)
        sample_dir.mkdir(parents=True, exist_ok=True)
        destination = sample_dir / "output.wav"
        shutil.copyfile(wav_file, destination)
        print(f"[{index:03d}] {wav_file.name} -> {destination}")

    return len(wav_files)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare audio data for Full-Duplex-Bench evaluation."
    )
    parser.add_argument(
        "--input_dir",
        required=True,
        help="Directory containing the raw .wav files (flat structure).",
    )
    parser.add_argument(
        "--output_dir",
        required=True,
        help="Directory where numbered sub-folders with output.wav files will be stored.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    processed_count = prepare_data_for_evaluation(args.input_dir, args.output_dir)
    print(f"Completed processing {processed_count} file(s).")


if __name__ == "__main__":
    main()
