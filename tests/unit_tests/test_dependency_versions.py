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
from __future__ import annotations

from pathlib import Path

from packaging.version import Version


def _parse_pinned_version(package_name: str) -> Version:
    """Read the pinned version of *package_name* from requirements/base.txt."""
    base_txt = Path(__file__).resolve().parents[2] / "requirements" / "base.txt"
    for line in base_txt.read_text().splitlines():
        stripped = line.strip()
        if stripped.lower().startswith(f"{package_name.lower()}=="):
            return Version(stripped.split("==")[1])
    raise LookupError(f"{package_name} not found in {base_txt}")


def test_pyjwt_pinned_at_least_2_13() -> None:
    """PyJWT must be >= 2.13.0 to address 2026 security advisories."""
    pinned = _parse_pinned_version("pyjwt")
    assert pinned >= Version("2.13.0"), (
        f"pyjwt is pinned to {pinned}; expected >= 2.13.0 "
        "(see GitHub issue #4)"
    )


def test_pyjwt_importable_version() -> None:
    """Verify the installed PyJWT package reports >= 2.13.0."""
    import jwt

    installed = Version(jwt.__version__)
    assert installed >= Version("2.13.0"), (
        f"Installed PyJWT version is {installed}; expected >= 2.13.0"
    )
