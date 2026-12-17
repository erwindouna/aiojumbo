"""Tests for the Jumbo login."""

import base64
import json
import time
from typing import Any
from unittest.mock import patch

import pytest
from aiohttp import ClientError, ClientSession
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from yarl import URL

from aiojumbo import (
    JumboAuthenticationError,
    JumboConnectionError,
    JumboError,
    JumboResponseError,
    JumboTimeoutError,
    Tokens,
    async_refresh_tokens,
    async_request_tokens,
    create_authorization_request,
)

AUTH_HOST = "auth.jumbo.com"
TOKEN_PATH = "/oauth/token"


def _id_token(claims: dict[str, Any]) -> str:
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"header.{payload}.signature"


def _token_response(**extra: Any) -> Response:
    return Response(
        status=200,
        content_type="application/json",
        text=json.dumps({"access_token": "new-access", "expires_in": 86400, "token_type": "Bearer", **extra}),
    )


def test_create_authorization_request() -> None:
    """Test the login address carries the PKCE challenge and the app's parameters."""
    request = create_authorization_request()
    url = URL(request.url)

    assert request.url.startswith(f"https://{AUTH_HOST}/authorize?")
    assert url.query["state"] == request.state
    assert url.query["code_challenge_method"] == "S256"
    assert url.query["redirect_uri"] == "jumbo://callbacks/login"
    assert url.query["scope"] == "openid profile email offline_access"
    assert url.query["audience"] == "https://jumbo.com/web"
    assert request.code_verifier not in request.url
    assert create_authorization_request().state != request.state


@pytest.mark.parametrize("redirect", ["jumbo://callbacks/login?code=the-code&state={state}", " the-code\n"], ids=["address", "code"])
async def test_request_tokens(aresponses: ResponsesMockServer, redirect: str) -> None:
    """Test finishing a login with the address it ended on, or with only the code."""
    request = create_authorization_request()
    form: dict[str, str] = {}

    async def handler(received: Request) -> Response:
        form.update({key: str(value) for key, value in (await received.post()).items()})
        return _token_response(refresh_token="new-refresh", id_token=_id_token({"https://jumbo.com/customerId": 12345}))

    aresponses.add(AUTH_HOST, TOKEN_PATH, "POST", handler)
    async with ClientSession() as session:
        tokens = await async_request_tokens(session, request, redirect.format(state=request.state))

    assert tokens.access_token == "new-access"
    assert tokens.refresh_token == "new-refresh"
    assert tokens.customer_id == "12345"
    assert tokens.expires_at == pytest.approx(time.time() + 86400, abs=5)
    assert form == {
        "client_id": "JxF3wi1b7MOTd9qXutaxqd9uHt4KmG3U",
        "redirect_uri": "jumbo://callbacks/login",
        "grant_type": "authorization_code",
        "code": "the-code",
        "code_verifier": request.code_verifier,
    }


async def test_request_tokens_state_mismatch() -> None:
    """Test a login that belongs to another authorization request is refused."""
    request = create_authorization_request()
    async with ClientSession() as session:
        with pytest.raises(JumboAuthenticationError, match="does not belong"):
            await async_request_tokens(session, request, "jumbo://callbacks/login?code=the-code&state=other")


@pytest.mark.parametrize(
    ("response", "refresh_token"),
    [
        pytest.param({"refresh_token": "rotated"}, "rotated", id="rotated"),
        pytest.param({}, "refresh", id="not_rotated"),
    ],
)
async def test_refresh_tokens(aresponses: ResponsesMockServer, tokens: Tokens, response: dict[str, str], refresh_token: str) -> None:
    """Test a refresh keeps the customer ID and takes over a rotated refresh token."""
    aresponses.add(AUTH_HOST, TOKEN_PATH, "POST", _token_response(**response))
    async with ClientSession() as session:
        refreshed = await async_refresh_tokens(session, tokens)

    assert refreshed.access_token == "new-access"
    assert refreshed.refresh_token == refresh_token
    assert refreshed.customer_id == "12345"


@pytest.mark.parametrize(
    ("response", "error"),
    [
        pytest.param(Response(status=403, text='{"error": "invalid_grant"}'), JumboAuthenticationError, id="invalid_grant"),
        pytest.param(Response(status=500, text="oops"), JumboConnectionError, id="server_error"),
        pytest.param(Response(status=200, text="<html>"), JumboResponseError, id="no_json"),
        pytest.param(Response(status=200, text='{"access_token": "new-access"}'), JumboResponseError, id="missing_fields"),
        pytest.param(_token_response(id_token="broken"), JumboResponseError, id="broken_id_token"),
    ],
)
async def test_refresh_tokens_errors(aresponses: ResponsesMockServer, tokens: Tokens, response: Response, error: type[JumboError]) -> None:
    """Test the errors of the token endpoint."""
    aresponses.add(AUTH_HOST, TOKEN_PATH, "POST", response)
    async with ClientSession() as session:
        with pytest.raises(error):
            await async_refresh_tokens(session, tokens)


@pytest.mark.parametrize(
    ("side_effect", "error"),
    [pytest.param(TimeoutError, JumboTimeoutError, id="timeout"), pytest.param(ClientError, JumboConnectionError, id="client_error")],
)
async def test_refresh_tokens_connection_errors(tokens: Tokens, side_effect: type[Exception], error: type[JumboError]) -> None:
    """Test connection problems while requesting tokens."""
    async with ClientSession() as session:
        with patch.object(ClientSession, "post", side_effect=side_effect), pytest.raises(error):
            await async_refresh_tokens(session, tokens)
