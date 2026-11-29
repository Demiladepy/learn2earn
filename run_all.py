"""Run the whole LROI pipeline: raw data -> panel -> modules -> certified ranking -> metrics.

    python run_all.py                     # uses data/raw
    python run_all.py --raw-dir some/dir  # e.g. the synthetic test fixture
"""
import argparse
import json
import sys
import time
from pathlib import Path

from src import config, m1_panel, m2_ledger, m3_retention, m4_forecast, m5_typology, m6_certify, m7_econ, m10_roi, metrics


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, default=config.RAW)
    args = ap.parse_args()
    missing = [f for f in config.CASE_FILES.values() if not (args.raw_dir / f).exists()]
    if missing:
        print(f"Missing case files in {args.raw_dir}: {missing}")
        return 1
    if metrics.PATH.exists():
        metrics.PATH.unlink()  # metrics.json is rebuilt from scratch on every run
    steps = [("M1 audit and panel", lambda: m1_panel.build(args.raw_dir)), ("M2 ledger", m2_ledger.build),
             ("M3 retention", m3_retention.build), ("M4 forecast", m4_forecast.build),
             ("M5 typology", m5_typology.build), ("M7 economic cost", m7_econ.build),
             ("M10 learning return on investment", m10_roi.build),
             ("M6 certified targeting", m6_certify.build)]
    for name, fn in steps:
        t = time.time()
        fn()
        print(f"[ok] {name} ({time.time() - t:.1f}s)")
    metrics.write_tex()
    print(f"[ok] {metrics.PATH.relative_to(config.ROOT)} and results/metrics.tex written")
    synthetic = (args.raw_dir / "SYNTHETIC_DO_NOT_USE.txt").exists()
    (config.PROCESSED / "run_info.json").write_text(json.dumps({"synthetic": synthetic, "built": time.strftime("%Y-%m-%d %H:%M")}))
    if synthetic:
        print("\n*** SYNTHETIC FIXTURE: these numbers are not findings. ***")
    return 0


if __name__ == "__main__":
    sys.exit(main())
