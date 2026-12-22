"""The data-source line in the footer must resolve, not sit on a loading state for ever.

The auditor found it stuck on "…": the page fetched /api/health and wrote the description into the
footer, with no failure path at all, so a refused, slow or malformed answer left a permanent loading
state and no way to tell whether the numbers below it were fresh. These tests hold the three things
that fix it: a failure path, a timeout, and a script that still parses.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from app.ui import PAGE


def _inline_script() -> str:
    blocks = re.findall(r"<script>(.*?)</script>", PAGE, flags=re.S)
    assert blocks, "the page has no inline script"
    return "\n".join(blocks)


def test_the_health_call_has_a_failure_path():
    script = _inline_script()
    assert "setSource" in script, "the footer line is not written through one place"
    assert "تعذّر قراءة وصف البيانات" in script, "there is no sentence for the case where it cannot be read"
    # the fetch that fills the line must be followed by a catch somewhere in its chain
    health = script.split('fetch("/api/health"', 1)[1]
    chain = health.split("})();", 1)[0]
    assert ".catch(" in chain, "a failed health call leaves the footer on a loading state"


def test_the_health_call_cannot_hang_for_ever():
    assert "AbortController" in _inline_script(), "there is no timeout on the health call"


def test_the_years_call_cannot_fail_silently():
    script = _inline_script()
    years = script.split('fetch("/api/years"', 1)[1].split("loadTable();", 1)[0]
    assert ".catch(" in years, "a failed years call leaves an empty selector and no message"


def test_the_page_script_still_parses():
    node = shutil.which("node")
    if node is None:
        return  # the suite runs on a machine without node; CI installs it and runs this
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as handle:
        handle.write(_inline_script())
        path = handle.name
    result = subprocess.run([node, "--check", path], capture_output=True, text=True)
    Path(path).unlink(missing_ok=True)
    assert result.returncode == 0, result.stderr
