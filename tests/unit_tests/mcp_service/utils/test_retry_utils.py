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

"""Unit tests for MCP service retry utilities."""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import OperationalError

from superset.mcp_service.utils.retry_utils import (
    async_retry_database_operation,
    async_retry_on_exception,
    exponential_backoff,
    retry_database_operation,
    retry_on_exception,
    retry_screenshot_operation,
    RetryableOperation,
)


class TestExponentialBackoff:
    def test_grows_exponentially_without_jitter(self):
        assert exponential_backoff(0, base_delay=1.0, jitter=False) == 1.0
        assert exponential_backoff(1, base_delay=1.0, jitter=False) == 2.0
        assert exponential_backoff(2, base_delay=1.0, jitter=False) == 4.0
        assert exponential_backoff(3, base_delay=1.0, jitter=False) == 8.0

    def test_respects_max_delay(self):
        assert (
            exponential_backoff(10, base_delay=1.0, max_delay=5.0, jitter=False) == 5.0
        )

    def test_custom_base_delay(self):
        assert exponential_backoff(2, base_delay=0.5, jitter=False) == 2.0

    def test_jitter_stays_within_25_percent_band(self):
        base = exponential_backoff(3, base_delay=1.0, jitter=False)  # 8.0
        for _ in range(50):
            delay = exponential_backoff(3, base_delay=1.0, jitter=True)
            assert base * 0.75 <= delay <= base * 1.25

    def test_delay_never_negative(self):
        for _ in range(50):
            assert exponential_backoff(0, base_delay=0.001, jitter=True) >= 0


class TestRetryOnException:
    def test_returns_result_without_retry_on_success(self):
        mock = MagicMock(return_value="ok")

        @retry_on_exception(max_attempts=3)
        def func():
            return mock()

        assert func() == "ok"
        assert mock.call_count == 1

    @patch("superset.mcp_service.utils.retry_utils.time.sleep")
    def test_retries_then_succeeds(self, sleep_mock):
        mock = MagicMock(
            side_effect=[ConnectionError("boom"), ConnectionError("boom"), "ok"]
        )

        @retry_on_exception(max_attempts=3, base_delay=0.01)
        def func():
            return mock()

        assert func() == "ok"
        assert mock.call_count == 3
        assert sleep_mock.call_count == 2

    @patch("superset.mcp_service.utils.retry_utils.time.sleep")
    def test_raises_last_exception_after_exhausting_attempts(self, sleep_mock):
        error = ConnectionError("still broken")
        mock = MagicMock(side_effect=error)

        @retry_on_exception(max_attempts=3, base_delay=0.01)
        def func():
            return mock()

        with pytest.raises(ConnectionError, match="still broken"):
            func()
        assert mock.call_count == 3
        # No sleep after the final failed attempt.
        assert sleep_mock.call_count == 2

    @patch("superset.mcp_service.utils.retry_utils.time.sleep")
    def test_non_retryable_exception_raised_immediately(self, sleep_mock):
        mock = MagicMock(side_effect=ValueError("nope"))

        @retry_on_exception(max_attempts=3, exceptions=(ConnectionError,))
        def func():
            return mock()

        with pytest.raises(ValueError, match="nope"):
            func()
        assert mock.call_count == 1
        sleep_mock.assert_not_called()

    def test_preserves_function_metadata(self):
        @retry_on_exception()
        def documented():
            """A docstring."""
            return 1

        assert documented.__name__ == "documented"
        assert documented.__doc__ == "A docstring."

    @patch("superset.mcp_service.utils.retry_utils.time.sleep")
    def test_passes_through_args_and_kwargs(self, mock_sleep):
        @retry_on_exception(max_attempts=2)
        def add(a, b, c=0):
            return a + b + c

        assert add(1, 2, c=3) == 6


class TestAsyncRetryOnException:
    async def test_returns_result_without_retry_on_success(self):
        calls = 0

        @async_retry_on_exception(max_attempts=3)
        async def func():
            nonlocal calls
            calls += 1
            return "ok"

        assert await func() == "ok"
        assert calls == 1

    @patch("superset.mcp_service.utils.retry_utils.asyncio.sleep")
    async def test_retries_then_succeeds(self, sleep_mock):
        calls = {"n": 0}

        @async_retry_on_exception(max_attempts=3, base_delay=0.01)
        async def func():
            calls["n"] += 1
            if calls["n"] < 3:
                raise ConnectionError("boom")
            return "ok"

        assert await func() == "ok"
        assert calls["n"] == 3
        assert sleep_mock.await_count == 2

    @patch("superset.mcp_service.utils.retry_utils.asyncio.sleep")
    async def test_raises_after_exhausting_attempts(self, mock_sleep):
        @async_retry_on_exception(max_attempts=2, base_delay=0.01)
        async def func():
            raise ConnectionError("broken")

        with pytest.raises(ConnectionError, match="broken"):
            await func()

    @patch("superset.mcp_service.utils.retry_utils.asyncio.sleep")
    async def test_non_retryable_raised_immediately(self, sleep_mock):
        calls = {"n": 0}

        @async_retry_on_exception(max_attempts=3, exceptions=(ConnectionError,))
        async def func():
            calls["n"] += 1
            raise ValueError("nope")

        with pytest.raises(ValueError, match="nope"):
            await func()
        assert calls["n"] == 1
        sleep_mock.assert_not_called()


class TestRetryableOperation:
    def test_success_does_not_suppress(self):
        op = RetryableOperation("op")
        assert op.__exit__(None, None, None) is False

    @patch("superset.mcp_service.utils.retry_utils.time.sleep")
    def test_retryable_exception_is_suppressed_until_max(self, sleep_mock):
        op = RetryableOperation("op", max_attempts=3, base_delay=0.01)
        # First two retryable failures should be suppressed (return True).
        assert op.__exit__(ConnectionError, ConnectionError("x"), None) is True
        assert op.current_attempt == 1
        assert op.__exit__(ConnectionError, ConnectionError("x"), None) is True
        assert op.current_attempt == 2
        # Third failure hits max attempts and is not suppressed.
        assert op.__exit__(ConnectionError, ConnectionError("x"), None) is False
        assert op.current_attempt == 3
        assert sleep_mock.call_count == 2

    def test_non_retryable_not_suppressed(self):
        op = RetryableOperation("op", exceptions=(ConnectionError,))
        assert op.__exit__(ValueError, ValueError("x"), None) is False
        assert op.current_attempt == 0

    def test_enter_returns_self(self):
        op = RetryableOperation("op")
        with op as ctx:
            assert ctx is op

    @patch("superset.mcp_service.utils.retry_utils.time.sleep")
    def test_should_retry(self, mock_sleep):
        op = RetryableOperation("op", max_attempts=2, base_delay=0.01)
        assert op.should_retry() is True
        op.__exit__(ConnectionError, ConnectionError("x"), None)
        assert op.current_attempt == 1
        assert op.should_retry() is True
        op.__exit__(ConnectionError, ConnectionError("x"), None)
        assert op.should_retry() is False


class TestConvenienceHelpers:
    def test_retry_database_operation_success(self):
        result = retry_database_operation(lambda x: x * 2, 21)
        assert result == 42

    @patch("superset.mcp_service.utils.retry_utils.time.sleep")
    def test_retry_database_operation_retries_operational_error(self, sleep_mock):
        calls = {"n": 0}

        def flaky():
            calls["n"] += 1
            if calls["n"] < 2:
                raise OperationalError("stmt", {}, Exception("db down"))
            return "recovered"

        assert retry_database_operation(flaky, max_attempts=3) == "recovered"
        assert calls["n"] == 2
        assert sleep_mock.call_count == 1

    def test_retry_database_operation_forwards_kwargs(self):
        assert retry_database_operation(lambda a, b=1: a + b, 2, b=3) == 5

    async def test_async_retry_database_operation_success(self):
        async def coro(value):
            return value + 1

        assert await async_retry_database_operation(coro, 41) == 42

    @patch("superset.mcp_service.utils.retry_utils.time.sleep")
    def test_retry_screenshot_operation_retries_oserror(self, sleep_mock):
        calls = {"n": 0}

        def flaky():
            calls["n"] += 1
            if calls["n"] < 2:
                raise OSError("disk")
            return b"image"

        assert retry_screenshot_operation(flaky) == b"image"
        assert calls["n"] == 2
        assert sleep_mock.call_count == 1
