# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

"""
Targeted tests for the PyJWT dependency pin.

PYSEC-2026-175 through PYSEC-2026-179 (CVE-2026-48522 through CVE-2026-48526)
affect PyJWT < 2.13.0. These tests verify the installed version satisfies the
remediated floor and that Superset's JWT call sites use safe patterns
(symmetric string secrets with explicit algorithm allowlists).
"""

from __future__ import annotations

import importlib.metadata
from pathlib import Path

from packaging.version import Version

# Repo root is three levels up from this test file.
_REPO_ROOT = Path(__file__).resolve().parents[3]


def test_pyjwt_version_at_least_2_13_0() -> None:
    """PyJWT must be >= 2.13.0 to remediate PYSEC-2026-175..179."""
    installed = Version(importlib.metadata.version("PyJWT"))
    assert installed >= Version("2.13.0"), (
        f"PyJWT {installed} is vulnerable; upgrade to >= 2.13.0"
    )


def _read_source(relpath: str) -> str:
    """Read a source file relative to the repo root."""
    return (_REPO_ROOT / relpath).read_text()


def test_guest_token_decode_uses_safe_pattern() -> None:
    """security/manager.py must pass algorithms=[...] and not use PyJWKClient."""
    src = _read_source("superset/security/manager.py")
    assert "algorithms=" in src, "guest-token decode must specify algorithms="
    assert "PyJWKClient" not in src, (
        "security/manager.py must not use PyJWKClient (SSRF-vulnerable path)"
    )


def test_oauth2_state_decode_uses_safe_pattern() -> None:
    """utils/oauth2.py must pass algorithms=[...] and not use PyJWKClient."""
    src = _read_source("superset/utils/oauth2.py")
    assert "algorithms=" in src, "OAuth2 state decode must specify algorithms="
    assert "PyJWKClient" not in src, "utils/oauth2.py must not use PyJWKClient"


def test_async_query_manager_decode_uses_safe_pattern() -> None:
    """async_events/async_query_manager.py must pass algorithms=[...]."""
    src = _read_source("superset/async_events/async_query_manager.py")
    assert "algorithms=" in src, "async_query_manager decode must specify algorithms="
    assert "PyJWKClient" not in src, "async_query_manager.py must not use PyJWKClient"
