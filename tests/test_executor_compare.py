""" "Test Executor Comparison"""

# pylint: disable=E0611

import logging
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

from src.lib.logging import setup_logger

logger = setup_logger(__name__, logging.INFO)


def cpu_work(n: int) -> int:
    """A CPU-bound task: sum of squares up to n."""
    # small CPU-bound calculation
    s = 0
    for i in range(n):
        s += i * i
    return s


def run_executor(executor_cls, tasks, workers=4):
    """Run the given executor class on the tasks and return elapsed time and results."""
    start = time.perf_counter()
    with executor_cls(max_workers=workers) as ex:
        results = list(ex.map(cpu_work, tasks))
    return time.perf_counter() - start, results


def test_thread_vs_process():
    """Compare ThreadPoolExecutor vs ProcessPoolExecutor performance."""
    tasks = [200000] * 12

    t_time, t_res = run_executor(ThreadPoolExecutor, tasks)
    p_time, p_res = run_executor(ProcessPoolExecutor, tasks)

    # ensure both produced results and timings are recorded
    assert len(t_res) == len(tasks)
    assert len(p_res) == len(tasks)
    assert isinstance(t_time, float)
    assert isinstance(p_time, float)

    # Timings for developer inspection (pytest shows captured output on
    # failure or -s)
    logger.info("ThreadPool: %.3fs, ProcessPool: %.3fs", t_time, p_time)
