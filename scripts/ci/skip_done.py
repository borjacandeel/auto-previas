"""Complemento de pytest usado por scripts/ci/run_tests.py: deja fuera los tests que ya terminaron en una pasada
anterior que acabó en un cierre nativo de Qt (la lista llega en el archivo de AUTOPREVIAS_CI_SKIP_DONE)."""
from __future__ import annotations

import os
from pathlib import Path


def _done() -> set[str]:
    p = os.environ.get("AUTOPREVIAS_CI_SKIP_DONE")
    if not p:
        return set()
    try:
        return {ln.strip() for ln in Path(p).read_text(encoding="utf-8").splitlines() if ln.strip()}
    except OSError:
        return set()


def pytest_collection_modifyitems(config, items):
    done = _done()
    if not done:
        return
    keep, skip = [], []
    for it in items:
        (skip if it.nodeid in done else keep).append(it)
    if skip:
        config.hook.pytest_deselected(items=skip)
        items[:] = keep
