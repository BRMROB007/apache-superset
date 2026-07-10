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

"""Unit tests for superset.utils.public_interfaces."""

import pytest

from superset.utils.public_interfaces import (
    compute_class_hash,
    compute_func_hash,
    compute_hash,
    get_warning_message,
)


def func_a(a, b):
    return a + b


def func_a_same_signature(a, b):  # noqa: ARG001
    # Same signature ``(a, b)`` as ``func_a`` but a different body.
    return a * b


def func_b(a, b, c):  # noqa: ARG001
    return None


class SampleClass:
    def __init__(self, a):
        self.a = a

    def public_method(self, x):
        return x

    def _private_method(self):
        return None


class TestComputeFuncHash:
    def test_is_deterministic(self):
        assert compute_func_hash(func_a) == compute_func_hash(func_a)

    def test_depends_only_on_signature_not_body(self):
        # ``func_a`` and ``func_a_same_signature`` share the signature (a, b)
        # and differ only in their body -> same hash.
        assert compute_func_hash(func_a) == compute_func_hash(func_a_same_signature)

    def test_different_signature_yields_different_hash(self):
        assert compute_func_hash(func_a) != compute_func_hash(func_b)

    def test_returns_non_empty_string(self):
        result = compute_func_hash(func_a)
        assert isinstance(result, str)
        assert result


class TestComputeClassHash:
    def test_is_deterministic(self):
        assert compute_class_hash(SampleClass) == compute_class_hash(SampleClass)

    def test_ignores_private_methods(self):
        class WithExtraPrivate:
            def __init__(self, a):
                self.a = a

            def public_method(self, x):
                return x

            def _private_method(self):
                return None

            def _another_private(self, y, z):
                return None

        assert compute_class_hash(SampleClass) == compute_class_hash(WithExtraPrivate)

    def test_changing_public_method_changes_hash(self):
        class Changed:
            def __init__(self, a):
                self.a = a

            def public_method(self, x, y):  # extra arg
                return x

        assert compute_class_hash(SampleClass) != compute_class_hash(Changed)


class TestComputeHash:
    def test_dispatches_to_function(self):
        assert compute_hash(func_a) == compute_func_hash(func_a)

    def test_dispatches_to_class(self):
        assert compute_hash(SampleClass) == compute_class_hash(SampleClass)

    def test_raises_on_invalid_object(self):
        with pytest.raises(Exception, match="Invalid object"):
            compute_hash(42)


class TestGetWarningMessage:
    def test_contains_key_details(self):
        message = get_warning_message(func_a, "expectedhash")
        assert "func_a" in message
        assert "expectedhash" in message
        assert "SIP-57" in message
        # Includes the indented source of the object.
        assert "def func_a" in message
