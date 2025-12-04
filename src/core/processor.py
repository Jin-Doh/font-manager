"""Core font processing utilities.

This module provides small, top-level functions that are safe to call
from a multiprocessing pool and a thin `FontProcessor` wrapper class.
"""

# pylint: disable=E0611
# pylint: disable=broad-except

import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import List, Tuple, Callable, Optional, Type

from tqdm import tqdm
from fontTools.subset import main as subset_main

from src.lib import logging, worker_optimizer as _wo
from src.lib import css_generator as css_gen

logger = logging.setup_logger(__name__, logging.logging.INFO)

# Configuration for subprocess execution
SUBPROCESS_CONFIG = {
    "timeout": 30,
    "retries": 2,
    "backoff": 1.0,
    "backoff_factor": 2.0,
}


def set_subprocess_config(
    *,
    timeout: Optional[int] = None,
    retries: Optional[int] = None,
    backoff: Optional[float] = None,
    backoff_factor: Optional[float] = None,
) -> None:
    """Update subprocess robustness configuration."""
    if timeout is not None:
        SUBPROCESS_CONFIG["timeout"] = int(timeout)
    if retries is not None:
        SUBPROCESS_CONFIG["retries"] = int(retries)
    if backoff is not None:
        SUBPROCESS_CONFIG["backoff"] = float(backoff)
    if backoff_factor is not None:
        SUBPROCESS_CONFIG["backoff_factor"] = float(backoff_factor)


# Unicode ranges used for subsetting.
UNICODE_RANGES = {
    "default": "U+0020-007E",
    "kr": "U+0020-007E,U+AC00-D7A3,U+3130-318F,U+1100-11FF",
}


def get_unicode_range(font_name: str) -> str:
    """Return an appropriate unicode range string for ``font_name``."""
    lower_name = font_name.lower()
    if "kr" in lower_name or "hangul" in lower_name or "noto" in lower_name:
        return UNICODE_RANGES["kr"]
    return UNICODE_RANGES["default"]


# Runtime config container to allow tests to inject alternate functions
RUNTIME: dict = {"subset_main": subset_main}


def process_single_font(file_path: Path, output_path: Path) -> str:
    """Process a single TTF file and write a WOFF2 output (In-Process)."""
    stem = file_path.stem
    unicodes = get_unicode_range(stem)

    args = [
        str(file_path),
        f"--output-file={str(output_path)}",
        "--flavor=woff2",
        f"--unicodes={unicodes}",
        "--layout-features=*",
        "--no-subset-tables+=FFTM",
        "--desubroutinize",
        "--obfuscate-names",
    ]

    try:
        RUNTIME["subset_main"](args)
    except SystemExit as exc:
        return f"Fail: {file_path.name} - exit({exc.code})"
    except Exception as exc:
        return f"Fail: {file_path.name} - {exc}"

    range_type = "KR" if unicodes == UNICODE_RANGES["kr"] else "Default"
    folder_name = output_path.parent.name

    return (
        f"Complete: [{folder_name}] {file_path.name} -> {output_path.name} "
        f"({range_type})"
    )


def process_single_font_pair(args: Tuple[Path, Path]) -> str:
    """Wrapper that accepts a (input, output) tuple for executor.map."""
    inp, out = args
    return process_single_font(inp, out)


def process_subprocess_pair(args: Tuple[Path, Path]) -> str:
    """Run fonttools subset in a separate subprocess for the (in, out) pair."""
    inp, out = args
    stem = inp.stem
    unicodes = get_unicode_range(stem)

    cmd = [
        "python",
        "-m",
        "fontTools.subset",
        str(inp),
        f"--output-file={str(out)}",
        "--flavor=woff2",
        f"--unicodes={unicodes}",
        "--layout-features=*",
        "--no-subset-tables+=FFTM",
        "--desubroutinize",
        "--obfuscate-names",
    ]

    timeout = SUBPROCESS_CONFIG.get("timeout", 30)
    retries = SUBPROCESS_CONFIG.get("retries", 2)
    backoff = SUBPROCESS_CONFIG.get("backoff", 1.0)
    factor = SUBPROCESS_CONFIG.get("backoff_factor", 2.0)

    attempt = 0
    last_err: Optional[BaseException] = None

    while attempt <= retries:
        attempt += 1
        logger.debug(
            "Running subprocess for %s (attempt %d/%d)", inp.name, attempt, retries + 1
        )

        try:
            proc = subprocess.run(
                cmd, check=True, timeout=timeout, capture_output=True, text=True
            )
            # Success
            if proc.stdout:
                logger.debug("Subprocess stdout for %s: %s", inp.name, proc.stdout)

            range_type = "KR" if unicodes == UNICODE_RANGES["kr"] else "Default"
            folder_name = out.parent.name
            return f"Complete: [{folder_name}] {inp.name} -> {out.name} ({range_type})"

        except subprocess.CalledProcessError as exc:
            last_err = exc
            logger.warning(
                "Subprocess failed for %s (attempt %d/%d): %s",
                inp.name,
                attempt,
                retries + 1,
                exc,
            )
        except subprocess.TimeoutExpired as exc:
            last_err = exc
            logger.warning(
                "Timeout on %s (attempt %d/%d): %s", inp.name, attempt, retries + 1, exc
            )
        except Exception as exc:
            last_err = exc
            logger.exception(
                "Unexpected error running subprocess for %s: %s", inp.name, exc
            )

        # Exponential Backoff logic
        if attempt <= retries:
            sleep_time = float(backoff) * (float(factor) ** float(attempt - 1))
            logger.info("Retrying %s after %.1fs...", inp.name, sleep_time)
            time.sleep(sleep_time)

    # If logic reaches here, retries are exhausted
    stderr_text = None
    if isinstance(last_err, subprocess.CalledProcessError):
        stderr_text = getattr(last_err, "stderr", None)
    elif isinstance(last_err, subprocess.TimeoutExpired):
        stderr_text = getattr(last_err, "stderr", None)

    err_msg = f"Fail: {inp.name} - {last_err}"
    if stderr_text:
        err_msg += f"; stderr: {stderr_text}"

    return err_msg


def discover_font_files(assets_dir: Path) -> List[Path]:
    """Return all TTF files found under ``assets_dir``'s static folders."""
    return list(assets_dir.glob("**/static/*.ttf"))


def prepare_tasks(
    font_files: List[Path], assets_dir: Path, dist_dir: Path
) -> List[Tuple[Path, Path]]:
    """Prepare (input, output) task pairs and ensure target folders exist."""
    tasks: List[Tuple[Path, Path]] = []

    for file_path in font_files:
        relative_path = file_path.relative_to(assets_dir)
        font_family_name = relative_path.parts[0]

        target_dir = dist_dir / font_family_name
        target_dir.mkdir(parents=True, exist_ok=True)

        output_filename = f"{file_path.stem}.woff2"
        output_path = target_dir / output_filename

        tasks.append((file_path, output_path))

    return tasks


def process_fonts(
    assets_dir: Path = Path("assets"),
    dist_dir: Path = Path("dist"),
    max_workers: Optional[int] = None,
    *,
    executor_cls: Optional[Type] = None,
    subset_main_func: Optional[Callable] = None,
    use_subprocess: Optional[bool] = None,
) -> List[str]:
    """Run the full pipeline and return a list of result messages."""

    if not assets_dir.exists():
        return [f"Fail: '{assets_dir}' directory does not exist."]

    font_files = discover_font_files(assets_dir)
    if not font_files:
        return [
            f"Fail: No .ttf files found in the static folders under '{assets_dir}'."
        ]

    tasks = prepare_tasks(font_files, assets_dir, dist_dir)

    # Determine worker count
    if max_workers is None:
        try:
            workers = _wo.get_optimal_worker_count()
        except ImportError:
            workers = os.cpu_count() or 4
    else:
        workers = max_workers

    results: List[str] = []
    total = len(tasks)
    if total == 0:
        return results

    chunksize = max(1, total // (workers * 4))
    executor_cls = executor_cls or ProcessPoolExecutor

    # Adjust executor and subprocess settings based on injection logic
    if subset_main_func is not None:
        if executor_cls is ProcessPoolExecutor:
            executor_cls = ThreadPoolExecutor
        RUNTIME["subset_main"] = subset_main_func
        use_subprocess = False

    # Determine execution strategy
    if use_subprocess is None:
        try:
            use_subprocess = _wo.should_use_subprocess()
        except ImportError:
            use_subprocess = False

    runner = process_subprocess_pair if use_subprocess else process_single_font_pair

    with executor_cls(max_workers=workers) as executor:
        for res in tqdm(
            executor.map(runner, tasks, chunksize=chunksize),
            total=total,
            desc="변환 중",
            unit="file",
        ):
            results.append(res)

    # Generate CSS files per family containing @font-face rules for produced WOFF2 files
    try:
        # group woff2 files by their parent directory (family folder)
        produced = list(dist_dir.rglob("*.woff2"))
        families: dict = {}
        for p in produced:
            fam = p.parent.name
            families.setdefault(fam, []).append(p.name)

        for fam, files in families.items():
            css_lines = []
            for fname in files:
                css_lines.append(css_gen.generate_font_face_css(fam, fname))

            target_css = dist_dir / fam / "fonts.css"
            target_css.write_text("\n".join(css_lines))
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("CSS generation failed: %s", exc)

    return results


class FontProcessor:
    """Thin wrapper around the module-level API for easier consumption."""

    def __init__(
        self,
        assets_dir: Path = Path("assets"),
        dist_dir: Path = Path("dist"),
        max_workers: int = 4,
    ) -> None:
        self.assets_dir = assets_dir
        self.dist_dir = dist_dir
        self.max_workers = max_workers

    def process(self) -> List[str]:
        """Process fonts and return result messages."""
        return process_fonts(self.assets_dir, self.dist_dir, self.max_workers)
