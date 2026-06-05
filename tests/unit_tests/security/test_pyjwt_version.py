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

"""Verify PyJWT is pinned at a version free of known advisories (PYSEC-2026-*)."""

from __future__ import annotations

from pathlib import Path

import jwt
from packaging.version import Version


MINIMUM_SAFE_VERSION = Version("2.13.0")
REQUIREMENTS_FILE = Path(__file__).resolve().parents[3] / "requirements" / "base.txt"


def test_pyjwt_runtime_version_is_safe() -> None:
    """The installed PyJWT version must be >= 2.13.0 (fixes five 2026 advisories)."""
    installed = Version(jwt.__version__)
    assert installed >= MINIMUM_SAFE_VERSION, (
        f"PyJWT {installed} has known vulnerabilities; "
        f"upgrade to >= {MINIMUM_SAFE_VERSION}"
    )


def test_pyjwt_pinned_version_in_requirements() -> None:
    """requirements/base.txt must pin PyJWT >= 2.13.0."""
    contents = REQUIREMENTS_FILE.read_text()
    for line in contents.splitlines():
        stripped = line.strip()
        if stripped.startswith("pyjwt=="):
            pinned = Version(stripped.split("==")[1])
            assert pinned >= MINIMUM_SAFE_VERSION, (
                f"requirements/base.txt pins PyJWT {pinned}; "
                f"must be >= {MINIMUM_SAFE_VERSION}"
            )
            return
    raise AssertionError("pyjwt pin not found in requirements/base.txt")
