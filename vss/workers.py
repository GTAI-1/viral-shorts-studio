"""Draws pictures in a few processes at once. Each style's run.py has a function work(job) that this calls."""
import os
from multiprocessing import get_context


def _one(args):
    from .project import runner
    style, job = args
    return runner(style).work(job)


def share(style, jobs, total, small=False):
    """jobs = [job, ...]; work(job) returns how many pictures it made. Set VSS_WORKERS to change how many run at once."""
    n = 1 if small else min(int(os.environ.get("VSS_WORKERS", 3)), len(jobs))
    done = 0
    if n == 1:
        for j in jobs:
            done += _one((style, j))
            print(f"  {done}/{total}", flush=True)
        return
    with get_context("spawn").Pool(n, maxtasksperchild=4) as pool:
        for k in pool.imap_unordered(_one, [(style, j) for j in jobs]):
            done += k
            print(f"  {done}/{total}", flush=True)


def _ask(args):
    from .project import runner
    style, job = args
    return runner(style).examine(job)


def ask(style, jobs):
    """The same for questions: examine(job) returns a list, and all the lists come back as one."""
    with get_context("spawn").Pool(min(int(os.environ.get("VSS_WORKERS", 3)), len(jobs))) as pool:
        return sum(pool.map(_ask, [(style, j) for j in jobs], chunksize=1), [])
