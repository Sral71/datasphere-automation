"""Shared fixtures – patch environment and HTTP before any test runs."""
import os
import pytest
import responses as resp_lib

# Provide all required env vars before settings.py is imported
os.environ.setdefault("DATASPHERE_BASE_URL", "https://test.hcs.cloud.sap")
os.environ.setdefault("DATASPHERE_CLIENT_ID", "test-client-id")
os.environ.setdefault("DATASPHERE_CLIENT_SECRET", "test-secret")
os.environ.setdefault("DATASPHERE_TOKEN_URL", "https://test.auth.hana.ondemand.com/oauth/token")
os.environ.setdefault("DATASPHERE_DEFAULT_SPACE", "TEST_SPACE")


@pytest.fixture
def mock_token(responses):
    """Pre-register a successful token response."""
    responses.add(
        resp_lib.POST,
        "https://test.auth.hana.ondemand.com/oauth/token",
        json={"access_token": "fake-token", "expires_in": 3600},
        status=200,
    )


@pytest.fixture
def responses():
    """Activate the responses mock library for the test."""
    with resp_lib.RequestsMock() as rsps:
        yield rsps
