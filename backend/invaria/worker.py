"""Isolate native parsing failures from the HTTP process. Never executes target code."""

import json
import sys
from pathlib import Path

from .config import settings
from .engine import analyze
from .ingestion import inventory
from .models import Finding
from .process import run_bounded


def isolated_analysis(root):
    result = run_bounded(
        [sys.executable, "-I", "-m", "invaria.worker", str(root.resolve())],
        timeout=120,
        worker_env={
            "INVARIA_MAX_FILES": str(settings.max_files),
            "INVARIA_MAX_FILE_BYTES": str(settings.max_file_bytes),
            "INVARIA_MAX_TOTAL_BYTES": str(settings.max_total_bytes),
        },
    )
    if result.returncode != 0:
        raise ValueError(
            "Source parser could not complete this repository. The API is still available; review unsupported source complexity."
        )
    report = json.loads(result.stdout)
    report["findings"] = [Finding.model_validate(f) for f in report["findings"]]
    return report


if __name__ == "__main__":
    # A per-process address-space limit on Linux adds a bound around native parsers.
    if sys.platform != "win32":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (1024 * 1024 * 1024, 1024 * 1024 * 1024))
    files, _ = inventory(Path(sys.argv[1]))
    report = analyze(files)
    report["findings"] = [f.model_dump() for f in report["findings"]]
    print(json.dumps(report))
