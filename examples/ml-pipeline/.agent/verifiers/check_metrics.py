#!/usr/bin/env python3
"""Verifier: the best experiment must clear the quality gate and beat baseline.

`aes sync` wires this as a Claude PreToolUse hook (see verifiers.yaml). The hook
passes ``--gate <id>`` and ``--match <pattern>``. Exit 0 = PASS (allow the tool
call); exit 2 = FAIL (block it, and stderr is surfaced back to the agent).

Metrics are read from ``$AES_METRICS_JSON`` (default ``artifacts/metrics.json``):

    {"best_score": 0.61, "gate": 0.60, "baseline": 0.33}
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", default="metrics-beat-baseline")
    ap.add_argument("--match", default="")
    args = ap.parse_args()

    metrics_path = Path(os.environ.get("AES_METRICS_JSON", "artifacts/metrics.json"))
    if not metrics_path.exists():
        # No metrics produced yet — nothing to gate; do not block.
        print(f"[{args.gate}] no metrics at {metrics_path}; skipping gate", file=sys.stderr)
        return 0

    data = json.loads(metrics_path.read_text())
    best = float(data.get("best_score", 0.0))
    gate = float(data.get("gate", 0.0))
    baseline = float(data.get("baseline", 0.0))

    reasons = []
    if best < gate:
        reasons.append(f"best_score {best:.3f} below gate {gate:.3f}")
    if best <= baseline:
        reasons.append(f"best_score {best:.3f} does not beat baseline {baseline:.3f}")

    if reasons:
        print(f"[{args.gate}] BLOCK: " + "; ".join(reasons), file=sys.stderr)
        return 2
    print(f"[{args.gate}] PASS: best_score {best:.3f} clears gate {gate:.3f}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
