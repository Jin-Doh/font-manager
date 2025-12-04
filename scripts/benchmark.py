"""Simple benchmark to compare ThreadPool, ProcessPool, and Subprocess modes.

Usage:
    python3 scripts/benchmark.py

This will copy a small set of TTF files from `assets` into a temporary
workspace and run the pipeline in three modes, printing elapsed times.
"""

# pylint: disable=E0611

import shutil
import tempfile
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

import logging

from src.core.processor import process_fonts
from src.lib.logging import setup_logger

logger = setup_logger(__name__, logging.INFO)


def collect_sample_fonts(
    src_assets: Path,
    dest: Path,
    limit: int = 4,
) -> None:
    """Copy up to `limit` .ttf files into `dest` preserving family structure."""
    ttf_files = list(src_assets.glob("**/static/*.ttf"))[:limit]
    if not ttf_files:
        raise RuntimeError("No ttf files found in assets to benchmark")

    for i, f in enumerate(ttf_files):
        # create a family dir per file to mimic real layout
        fam_dir = dest / f"Family{i}" / "static"
        fam_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, fam_dir / f.name)


def run_mode(
    _name: str,
    assets_dir: Path,
    dist_dir: Path,
    **kwargs,
) -> float:
    """Run the font processing in the given mode and return elapsed time."""
    start = time.perf_counter()
    process_fonts(
        assets_dir=assets_dir,
        dist_dir=dist_dir,
        max_workers=2,
        **kwargs,
    )
    return time.perf_counter() - start


def main():
    """Main benchmark runner."""
    repo_root = Path(__file__).resolve().parents[1]
    src_assets = repo_root / "assets"

    with tempfile.TemporaryDirectory(prefix="fm-bench-") as tmp:
        tmp = Path(tmp)
        bench_assets = tmp / "assets"
        bench_dist = tmp / "dist"

        collect_sample_fonts(src_assets, bench_assets, limit=4)

        modes = [
            ("thread", {"executor_cls": ThreadPoolExecutor}),
            ("process", {"executor_cls": ProcessPoolExecutor}),
            ("subprocess", {"use_subprocess": True}),
            (
                "process+subprocess",
                {
                    "executor_cls": ProcessPoolExecutor,
                    "use_subprocess": True,
                },
            ),
        ]

        results = {}
        for name, kwargs in modes:
            logger.info("Running mode: %s with kwargs=%s", name, kwargs)
            # warmup
            t = run_mode(name, bench_assets, bench_dist, **kwargs)
            logger.info("  elapsed: %.2fs", t)
            results[name] = t

        logger.info("\nSummary:")
        for k, v in results.items():
            logger.info("  %s: %.2fs", k, v)


if __name__ == "__main__":
    main()
