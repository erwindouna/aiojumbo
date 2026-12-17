"""Login for the Jumbo API: OAuth2 authorization code with PKCE."""

import base64
import binascii
import hashlib
import secrets
import time
from typing import Any

import orjson
from aiohttp import ClientError, ClientSession, ClientTimeout
from yarl import URL

from aiojumbo.const import AUDIENCE, AUTH_URL, AUTHORIZE_PATH, CLIENT_ID, CUSTOMER_ID_CLAIM, OAUTH_PATH, REDIRECT_URI, SCOPE, USER_AGENT
from aiojumbo.exceptions import JumboAuthenticationError, JumboConnectionError, JumboResponseError, JumboTimeoutError
from aiojumbo.models.auth import AuthorizationRequest, Tokens


def _urlsafe(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def create_authorization_request() -> AuthorizationRequest:
    """Create a login for the user to complete in a browser.

    After the login the browser is sent to a `jumbo://callbacks/login?code=...`
    address that only the Jumbo app can open. Pass that address, together with
    the returned request, to `async_request_tokens`.
    """
    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    url = (URL(AUTH_URL) / AUTHORIZE_PATH.removeprefix("/")).with_query(
        {
            "client_id": CLIENT_ID,
            "audience": AUDIENCE,
            "redirect_uri": REDIRECT_URI,
            "scope": SCOPE,
            "response_type": "code",
            "response_mode": "query",
            "state": state,
            "nonce": secrets.token_urlsafe(32),
            "code_challenge": _urlsafe(hashlib.sha256(code_verifier.encode()).digest()),
            "code_challenge_method": "S256",
            "platform": "mobile",
            "prompt": "login",
        }
    )
    return AuthorizationRequest(url=str(url), state=state, code_verifier=code_verifier)


def _code_from_redirect(request: AuthorizationRequest, redirect: str) -> str:
    """Return the authorization code from the address the login ended on, or the code itself."""
    if "code=" not in redirect:
        return redirect.strip()
    query = URL(redirect.strip()).query
    if query.get("state") != request.state:
        msg = "The login does not belong to this authorization request"
        raise JumboAuthenticationError(msg)
    return query["code"]


def _customer_id(id_token: str | None) -> str | None:
    """Read the customer ID from an ID token received from the token endpoint."""
    if id_token is None:
        return None
    try:
        payload = id_token.split(".")[1]
        claims = orjson.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, binascii.Error, orjson.JSONDecodeError) as err:
        msg = "Unexpected ID token from Jumbo"
        raise JumboResponseError(msg) from err
    customer_id = claims.get(CUSTOMER_ID_CLAIM)
    return None if customer_id is None else str(customer_id)


async def _request_tokens(session: ClientSession, form: dict[str, str], *, request_timeout: float) -> dict[str, Any]:
    url = URL(AUTH_URL) / OAUTH_PATH.removeprefix("/")
    try:
        response = await session.post(
            url,
            headers={"User-Agent": USER_AGENT},
            data={"client_id": CLIENT_ID, "redirect_uri": REDIRECT_URI, **form},
            timeout=ClientTimeout(total=request_timeout),
        )
        body = await response.text()
    except TimeoutError as err:
        msg = "Timeout while requesting tokens from Jumbo"
        raise JumboTimeoutError(msg) from err
    except ClientError as err:
        msg = "Error while requesting tokens from Jumbo"
        raise JumboConnectionError(msg) from err

    if response.status in (400, 401, 403):
        msg = f"Jumbo rejected the login: {body}"
        raise JumboAuthenticationError(msg)
    if response.status != 200:
        msg = f"Error {response.status} while requesting tokens from Jumbo: {body}"
        raise JumboConnectionError(msg)
    try:
        result: dict[str, Any] = orjson.loads(body)
    except orjson.JSONDecodeError as err:
        msg = "Unexpected token response from Jumbo"
        raise JumboResponseError(msg) from err
    return result


def _tokens(result: dict[str, Any], *, previous: Tokens | None = None) -> Tokens:
    try:
        return Tokens(
            access_token=result["access_token"],
            # Without rotation the token endpoint does not repeat the refresh token
            refresh_token=result.get("refresh_token") or previous.refresh_token if previous else result["refresh_token"],
            expires_at=time.time() + result["expires_in"],
            customer_id=_customer_id(result.get("id_token")) or (previous.customer_id if previous else None),
        )
    except KeyError as err:
        msg = "Unexpected token response from Jumbo"
        raise JumboResponseError(msg) from err


async def async_request_tokens(session: ClientSession, request: AuthorizationRequest, redirect: str, *, request_timeout: float = 10.0) -> Tokens:
    """Finish a login.

    Args:
    ----
        session: aiohttp session to use.
        request: The authorization request the user completed.
        redirect: The `jumbo://callbacks/login?code=...` address the login ended on, or only its code.
        request_timeout: Timeout for the request (in seconds).

    Returns:
    -------
        The tokens of the login.

    Raises:
    ------
        JumboAuthenticationError: The code is invalid, expired or belongs to another request.

    """
    result = await _request_tokens(
        session,
        {"grant_type": "authorization_code", "code": _code_from_redirect(request, redirect), "code_verifier": request.code_verifier},
        request_timeout=request_timeout,
    )
    return _tokens(result)


async def async_refresh_tokens(session: ClientSession, tokens: Tokens, *, request_timeout: float = 10.0) -> Tokens:
    """Get new tokens with the refresh token.

    The old refresh token may be invalid afterwards; store the returned tokens.

    Raises
    ------
        JumboAuthenticationError: The refresh token is no longer valid; log in again.

    """
    result = await _request_tokens(session, {"grant_type": "refresh_token", "refresh_token": tokens.refresh_token}, request_timeout=request_timeout)
    return _tokens(result, previous=tokens)
