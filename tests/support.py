# -*- coding: utf-8 -*-
"""Shared helpers for the regression scripts (kept out of the product code)."""
import os
import tempfile
import uuid
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]


def _candidate_bases():
    """Directories to try, most standard first, never inside the skill.

    ``tempfile.gettempdir()`` falls back to the current directory when
    ``TEMP``/``TMP`` are unset -- and the suite is usually run from the skill
    root, so scratch files would land there. Skip that case and use the Windows
    temp location instead.
    """
    candidates = [Path(tempfile.gettempdir())]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(Path(local) / "Temp")
    candidates.append(Path.home() / "AppData" / "Local" / "Temp")
    candidates.append(Path.cwd())
    out = []
    for path in candidates:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved == SKILL_ROOT or SKILL_ROOT in resolved.parents:
            continue
        if resolved not in [p for p in out]:
            out.append(resolved)
    return out


def make_tmp(prefix="dsa-"):
    """Create a temp directory that also works under a restricted token.

    ``tempfile.mkdtemp()`` creates the directory with ``mode=0o700``; on Windows
    (Python 3.12+) that writes a restrictive DACL and drops the inherited allow
    ACE, so a sandbox / AppContainer token -- e.g. the DSH sandbox -- can create
    the directory but can no longer write inside it. ``mkdir()`` with the
    default mode inherits normally, which keeps the suite runnable there.
    """
    errors = []
    for base in _candidate_bases():
        for _ in range(50):
            path = base / (prefix + uuid.uuid4().hex[:10])
            try:
                path.mkdir()
                return path
            except FileExistsError:
                continue
            except OSError as exc:
                errors.append("%s -> %s" % (base, exc))
                break
    raise RuntimeError(
        "cannot create a temp directory; tried:\n  " + "\n  ".join(errors))
