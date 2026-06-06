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
"""Verify the PyJWT dependency satisfies the minimum safe version.

PyJWT < 2.13.0 carries five 2026 advisories (CVE-2026-48522 through
CVE-2026-48526). While the vulnerable code paths are not reachable in
Superset's JWT call sites, the pin must stay at or above 2.13.0 to
prevent regression.
"""

from __future__ import annotations

import jwt
from packaging.version import Version


def test_pyjwt_minimum_safe_version() -> None:
    """PyJWT must be >= 2.13.0 to clear all five 2026 advisories."""
    assert Version(jwt.__version__) >= Version("2.13.0")


def test_symmetric_hs256_roundtrip() -> None:
    """HS256 encode/decode (the pattern Superset uses) works on this version."""
    secret = "test-secret-key"  # noqa: S105
    payload = {"sub": "guest", "aud": "superset"}
    token = jwt.encode(payload, secret, algorithm="HS256")
    decoded = jwt.decode(token, secret, algorithms=["HS256"], audience="superset")
    assert decoded["sub"] == "guest"
    assert decoded["aud"] == "superset"
