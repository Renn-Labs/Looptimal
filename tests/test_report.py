"""Behavior tests for the loop metrics report CLI."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPORT = Path(__file__).resolve().parents[1] / "scripts" / "loopprint-report.py"


def _run_report(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(REPORT), *args],
        capture_output=True, text=True, encoding="utf-8", timeout=10,
    )


@pytest.mark.parametrize(
    "duration",
    [
        pytest.param("1e309", id="exponent"),
        pytest.param(
            "1" + "0" * 4300,
            id="integer",
            marks=pytest.mark.skipif(
                not hasattr(sys, "get_int_max_str_digits"),
                reason="Python has no integer string conversion limit",
            ),
        ),
    ],
)
def test_report_skips_oversized_duration(tmp_path, monkeypatch, duration):
    monkeypatch.setenv("PYTHONINTMAXSTRDIGITS", "4300")
    metrics = tmp_path / "metrics.jsonl"
    metrics.write_text(
        f'{{"wall_ms":{duration},"accepted":true}}\n'
        '{"wall_ms":100,"accepted":true,"cost_usd":0.50}\n',
        encoding="utf-8",
    )

    result = _run_report(str(metrics), "--json")

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["total_iterations"] == report["accepted_count"] == 1
    assert report["total_wall_ms"] == 100
    assert report["total_cost_usd"] == 0.50
    assert report["skipped_lines"] == 1
