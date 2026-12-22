import ast
import hashlib
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from shared.fingerprint import key_hash, request_hash

URL = "https://example.invalid/%2f?a=1&b=2#top"


def test_canonical() -> None:
    assert key_hash("key") == hashlib.sha256(b"key").digest()
    assert request_hash(URL) == request_hash(
        custom_alias=None, expiry=None, longurl=URL
    )
    a = datetime.fromisoformat("2027-01-01T10:00:00Z")
    b = datetime.fromisoformat("2027-01-01T15:30:00+05:30")
    assert request_hash(URL, "A", a) == request_hash(
        expiry=b, longurl=URL, custom_alias="A"
    )
    assert request_hash(URL, "A", a) != request_hash(URL, "a", a)
    assert request_hash(URL, "A", a) != request_hash(URL, "A", a.replace(second=1))
    with pytest.raises(ValueError):
        request_hash(URL, expiry=a.replace(tzinfo=None))


@pytest.mark.parametrize(
    "other",
    [URL.replace("a=1&b=2", "b=2&a=1"), URL[:-1], URL.replace("%2f", "/"), URL + "2"],
)
def test_distinct(other: str) -> None:
    assert request_hash(URL) != request_hash(other)


def test_optimized_verification() -> None:
    path = Path("scripts/verify_infrastructure.py")
    env = dict(os.environ, GITHUB_ACTIONS="true", COMPOSE_PROJECT_NAME="verify-1-1")
    result = subprocess.run(
        [sys.executable, "-O", str(path)], env=env, capture_output=True, timeout=5
    )
    assert result.returncode != 0 and b"Require assertions" in result.stderr
    tree = ast.parse(path.read_text())
    assert not any(isinstance(n, ast.Assert) for n in ast.walk(tree))
    commands = [
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, str)
        and "assert " in n.value
    ]
    assert len(commands) == 2
    for cmd in commands:
        result = subprocess.run(
            [sys.executable, "-O", "-c", cmd], capture_output=True, timeout=5
        )
        assert result.returncode != 0 and b"optimized interpreter" in result.stderr
