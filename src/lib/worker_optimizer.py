"""Worker optimizer helpers.

This module provides a small set of helpers that encapsulate decisions
about how many worker processes to use and whether font processing
should be executed in isolated subprocesses. The heuristics are
conservative and configurable by parameters; they are intentionally
simple so tests are stable across environments.
"""

import os
from typing import Optional
from threading import Lock

# Module-level defaults that can be tuned by callers/tests. A setter
# is provided so code that wants a different behaviour can adjust these
# values at runtime (useful for CI/environment-specific tuning).
_DEFAULT_LOCK = Lock()
DEFAULT_RESERVE_CPUS: int = 1
# If None, an internal cap (min(8, cpu_count)) will be used.
DEFAULT_MAX_WORKERS: Optional[int] = None


def get_system_cpu_count() -> int:
    """Return the number of CPUs available on the system.

    Always return at least 1.
    """
    try:
        return os.cpu_count() or 1
    except Exception:
        return 1


def get_optimal_worker_count(
    reserve_cpus: Optional[int] = None,
    limit: Optional[int] = None,
) -> int:
    """Return an optimal number of worker processes to use.

    - `reserve_cpus`: how many CPUs to keep free for other work (default 1).
    - `limit`: optional upper bound for the returned worker count.

    The heuristic is: use (cpu_count - reserve_cpus) with a minimum of 1.
    """
    cpus = get_system_cpu_count()

    # Use module defaults when callers pass `None`.
    if reserve_cpus is None:
        reserve_cpus = DEFAULT_RESERVE_CPUS

    if limit is None:
        limit = DEFAULT_MAX_WORKERS

    workers = max(1, cpus - (reserve_cpus or 0))

    # Default cap when not explicitly provided by caller or DEFAULT_MAX_WORKERS.
    if limit is None:
        limit = max(1, min(8, cpus))

    workers = min(workers, limit)
    return workers


def set_defaults(
    reserve_cpus: Optional[int] = None, max_workers: Optional[int] = None
) -> None:
    """Set module defaults for optimizer heuristics.

    Args:
        reserve_cpus: number of CPUs to reserve (or ``None`` to leave unchanged).
        max_workers: upper bound on worker count (or ``None`` to leave unchanged).
    """
    global DEFAULT_RESERVE_CPUS, DEFAULT_MAX_WORKERS
    with _DEFAULT_LOCK:
        if reserve_cpus is not None:
            DEFAULT_RESERVE_CPUS = int(reserve_cpus)
        if max_workers is not None:
            DEFAULT_MAX_WORKERS = None if max_workers is None else int(max_workers)


def should_use_subprocess(isolated_default: bool = True) -> bool:
    """Return whether subprocess-based execution is preferred.

    For fontTools subsetting we prefer subprocess isolation by default to
    avoid issues with C extensions, global interpreter state, and to keep
    memory usage of workers independent. Tests or callers can override
    this behaviour.
    """
    # Prefer subprocess isolation when the machine has more than one CPU
    # and the default isolation preference is True. This avoids forcing
    # subprocesses on extremely constrained environments (like single-
    # CPU containers) while still giving isolation benefits on typical
    # developer machines.
    try:
        return bool(isolated_default) and get_system_cpu_count() > 1
    except Exception:
        return bool(isolated_default)
