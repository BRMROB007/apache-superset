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

"""Unit tests for MCP service URL utilities."""

from unittest.mock import patch

import pytest

from superset.mcp_service.utils.url_utils import (
    _is_local_url,
    get_mcp_service_url,
    get_superset_base_url,
)


class TestIsLocalUrl:
    @pytest.mark.parametrize(
        "url",
        [
            "http://localhost:9001",
            "http://127.0.0.1:8088",
            "http://0.0.0.0:5008",
        ],
    )
    def test_local_hosts(self, url):
        assert _is_local_url(url) is True

    def test_remote_host(self):
        assert _is_local_url("https://superset.example.com") is False

    def test_url_without_hostname_treated_as_local(self):
        assert _is_local_url("/relative/path") is True

    def test_unparseable_input_treated_as_local(self):
        assert _is_local_url(None) is True


def _config(values):
    """Build a mock ``current_app`` whose ``.config`` behaves like a dict."""

    class _App:
        config = values

    return _App()


class TestGetSupersetBaseUrl:
    def test_uses_user_friendly_url_and_strips_slash(self):
        app = _config({"WEBDRIVER_BASEURL_USER_FRIENDLY": "https://superset.io/"})
        with patch("superset.mcp_service.utils.url_utils.current_app", app):
            assert get_superset_base_url() == "https://superset.io"

    def test_falls_back_to_default_when_unset(self):
        app = _config({"WEBDRIVER_BASEURL_USER_FRIENDLY": ""})
        with patch("superset.mcp_service.utils.url_utils.current_app", app):
            assert get_superset_base_url() == "http://localhost:9001"

    def test_falls_back_to_default_on_error(self):
        # Missing key raises KeyError, which is caught -> default.
        app = _config({})
        with patch("superset.mcp_service.utils.url_utils.current_app", app):
            assert get_superset_base_url() == "http://localhost:9001"


class TestGetMcpServiceUrl:
    def test_explicit_override_wins(self):
        app = _config(
            {
                "MCP_SERVICE_URL": "https://mcp.example.com",
                "WEBDRIVER_BASEURL_USER_FRIENDLY": "https://superset.example.com",
            }
        )
        with patch("superset.mcp_service.utils.url_utils.current_app", app):
            assert get_mcp_service_url() == "https://mcp.example.com"

    def test_derives_from_remote_user_friendly_url(self):
        app = _config(
            {
                "MCP_SERVICE_URL": None,
                "WEBDRIVER_BASEURL_USER_FRIENDLY": "https://superset.example.com/",
            }
        )
        with patch("superset.mcp_service.utils.url_utils.current_app", app):
            assert get_mcp_service_url() == "https://superset.example.com/mcp"

    def test_local_user_friendly_url_falls_back_to_dev_default(self):
        app = _config(
            {
                "MCP_SERVICE_URL": None,
                "WEBDRIVER_BASEURL_USER_FRIENDLY": "http://localhost:9001",
            }
        )
        with patch("superset.mcp_service.utils.url_utils.current_app", app):
            assert get_mcp_service_url() == "http://localhost:5008"

    def test_falls_back_to_dev_default_on_error(self):
        app = _config({})  # missing keys -> KeyError caught
        with patch("superset.mcp_service.utils.url_utils.current_app", app):
            assert get_mcp_service_url() == "http://localhost:5008"
