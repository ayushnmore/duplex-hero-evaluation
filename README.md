# duplex-hero-evaluation

Reusable helper scripts that wrap the [Full-Duplex-Bench](https://github.com/DanielLin94144/Full-Duplex-Bench) tooling into a two-step pipeline:

1. Reshape raw `.wav` files into the rigid `N/output.wav` layout that the bench expects.
2. Run ASR + backchannel evaluation and print the final JSD, TOR, and Frequency metrics.

## Repository layout

| File | Purpose |
| --- | --- |
| `prepare_data.py` | Converts a folder of raw `.wav` files into numbered subdirectories, each containing `output.wav`. |
| `run_evaluation.py` | Executes the Full-Duplex-Bench ASR (`get_transcript/asr.py`) and evaluator (`evaluation/eval_backchannel.py`) and prints a condensed report. |

## 1. Environment setup

```bash
# 1. Clone Full-Duplex-Bench alongside this repository
git clone https://github.com/DanielLin94144/Full-Duplex-Bench.git

# 2. (Recommended) create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install core dependencies
pip install -r Full-Duplex-Bench/requirements.txt

# 4. Install the NeMo ASR toolkit (this download is large)
pip install "nemo_toolkit[asr]"

# 5. Sanity-check the Full-Duplex-Bench example
cd Full-Duplex-Bench
python evaluation/eval_backchannel.py --root_dir evaluation/example_data/pause_handling_example
cd -
```

> ✅ You should see numerical results for JSD, TOR, and Frequency when the example finishes.

## 2. Prepare evaluation data

Assume you collected wav files such as `H2H_Sample1_assistant.wav` and stored them under `data/raw_wavs`.

```bash
python prepare_data.py \
  --input_dir data/raw_wavs \
  --output_dir data/processed_samples
```

The script creates `data/processed_samples/1/output.wav`, `data/processed_samples/2/output.wav`, etc. Run it once per evaluation batch.

## 3. Run the evaluation

```bash
python run_evaluation.py \
  --data_dir data/processed_samples \
  --fdb_path ../Full-Duplex-Bench
```

What happens internally:

1. `get_transcript/asr.py --root_dir data/processed_samples` generates `output.json` timestamp files for each numbered folder.
2. `evaluation/eval_backchannel.py --root_dir data/processed_samples` scores the generated timing against the ICC baseline.
3. The script parses the evaluator output and prints a clean summary, e.g.:

```
=== FINAL REPORT ===
JSD (Timing Similarity): 0.1320 ± 0.0217 lower is better
TOR (Takeover Rate): 0.0450 ± 0.0103 lower is better
Frequency (per sec): 0.7300 ± 0.0500
```

You can now compare runs or archive the console output for experiment tracking.
