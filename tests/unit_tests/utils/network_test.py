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

"""Unit tests for superset.utils.network."""

import socket
import subprocess
from unittest.mock import MagicMock, patch

from superset.utils import network


class TestIsPortOpen:
    @patch("superset.utils.network.socket.socket")
    @patch("superset.utils.network.socket.getaddrinfo")
    def test_returns_true_when_connection_succeeds(self, getaddrinfo, socket_cls):
        getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 80))
        ]
        sock = MagicMock()
        socket_cls.return_value = sock

        assert network.is_port_open("127.0.0.1", 80) is True
        sock.settimeout.assert_called_once_with(network.PORT_TIMEOUT)
        sock.connect.assert_called_once_with(("127.0.0.1", 80))
        sock.close.assert_called_once()

    @patch("superset.utils.network.socket.socket")
    @patch("superset.utils.network.socket.getaddrinfo")
    def test_returns_false_when_all_connections_fail(self, getaddrinfo, socket_cls):
        getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 80)),
            (socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("::1", 80, 0, 0)),
        ]
        sock = MagicMock()
        sock.connect.side_effect = OSError("refused")
        socket_cls.return_value = sock

        assert network.is_port_open("127.0.0.1", 80) is False
        # Both address families are attempted before giving up.
        assert sock.connect.call_count == 2
        assert sock.close.call_count == 2

    @patch("superset.utils.network.socket.getaddrinfo", return_value=[])
    def test_returns_false_when_no_addresses(self, mock_getaddrinfo):
        assert network.is_port_open("nowhere", 80) is False


class TestIsHostnameValid:
    @patch("superset.utils.network.socket.getaddrinfo")
    def test_returns_true_when_resolvable(self, getaddrinfo):
        getaddrinfo.return_value = [object()]
        assert network.is_hostname_valid("example.com") is True
        getaddrinfo.assert_called_once_with("example.com", None)

    @patch(
        "superset.utils.network.socket.getaddrinfo",
        side_effect=socket.gaierror,
    )
    def test_returns_false_when_unresolvable(self, mock_getaddrinfo):
        assert network.is_hostname_valid("does-not-exist.invalid") is False


class TestIsHostUp:
    @patch("superset.utils.network.subprocess.call", return_value=0)
    @patch("superset.utils.network.platform.system", return_value="Linux")
    def test_returns_true_on_zero_exit_linux(self, mock_system, call_mock):
        assert network.is_host_up("example.com") is True
        assert call_mock.call_args[0][0] == ["ping", "-c", "1", "example.com"]

    @patch("superset.utils.network.subprocess.call", return_value=1)
    @patch("superset.utils.network.platform.system", return_value="Windows")
    def test_uses_n_flag_on_windows(self, mock_system, call_mock):
        assert network.is_host_up("example.com") is False
        assert call_mock.call_args[0][0] == ["ping", "-n", "1", "example.com"]

    @patch(
        "superset.utils.network.subprocess.call",
        side_effect=subprocess.TimeoutExpired(cmd="ping", timeout=5),
    )
    @patch("superset.utils.network.platform.system", return_value="Linux")
    def test_returns_false_on_timeout(self, mock_system, mock_call):
        assert network.is_host_up("example.com") is False
