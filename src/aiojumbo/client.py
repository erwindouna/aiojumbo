"""Base client for the Jumbo API."""

import asyncio
import time
from typing import TYPE_CHECKING, Any, Self

import orjson
from aiohttp import ClientError, ClientSession, ClientTimeout

from aiojumbo.auth import async_refresh_tokens
from aiojumbo.const import CLIENT_NAME, CLIENT_VERSION, GRAPHQL_URL, TOKEN_EXPIRY_MARGIN, USER_AGENT
from aiojumbo.exceptions import JumboAuthenticationError, JumboConnectionError, JumboResponseError, JumboTimeoutError

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from aiojumbo.models.auth import Tokens


def _is_unauthenticated(errors: list[dict[str, Any]] | None) -> bool:
    """Return whether the router or a service behind it refused the login."""
    return any(
        nested.get("extensions", {}).get("code") == "UNAUTHENTICATED"
        for error in errors or []
        for nested in (error, *error.get("extensions", {}).get("errors", []))
    )


class JumboClient:
    """Connection handling shared by all parts of the Jumbo API."""

    def __init__(
        self,
        tokens: Tokens | None = None,
        *,
        token_update_callback: Callable[[Tokens], Awaitable[None]] | None = None,
        session: ClientSession | None = None,
        request_timeout: float = 10.0,
    ) -> None:
        """Initialize the Jumbo object.

        Args:
        ----
            tokens: Tokens of a login; without them only products can be searched.
            token_update_callback: Called with the new tokens after each refresh, to store them.
            session: Optional aiohttp session to use.
            request_timeout: Timeout for API requests (in seconds).

        """
        self.tokens = tokens
        self._token_update_callback = token_update_callback
        self._session = session
        self._close_session = False
        self._request_timeout = request_timeout
        self._refresh_lock = asyncio.Lock()

    def _get_session(self) -> ClientSession:
        if self._session is None:
            self._session = ClientSession()
            self._close_session = True
        return self._session

    async def _access_token(self) -> str:
        """Return a valid access token, refreshing it first when it is about to expire."""
        # Jumbo replaces the refresh token on use, so two refreshes must never run at once
        async with self._refresh_lock:
            if self.tokens is None:
                msg = "Not logged in"
                raise JumboAuthenticationError(msg)
            if self.tokens.expires_at - time.time() < TOKEN_EXPIRY_MARGIN:
                self.tokens = await async_refresh_tokens(self._get_session(), self.tokens, request_timeout=self._request_timeout)
                if self._token_update_callback is not None:
                    await self._token_update_callback(self.tokens)
            return self.tokens.access_token

    async def _graphql(
        self,
        domain: str,
        operation: str,
        query: str,
        variables: dict[str, Any],
        *,
        authenticated: bool,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Run a GraphQL operation and return its data."""
        source = f"{CLIENT_NAME}-{domain}"
        headers = {
            "User-Agent": USER_AGENT,
            "apollographql-client-name": source,
            "apollographql-client-version": CLIENT_VERSION,
            "x-source": source,
            **(extra_headers or {}),
        }
        if authenticated:
            headers["Authorization"] = f"Bearer {await self._access_token()}"

        try:
            response = await self._get_session().post(
                GRAPHQL_URL,
                headers=headers,
                json={"operationName": operation, "query": query, "variables": variables},
                timeout=ClientTimeout(total=self._request_timeout),
            )
            body = await response.text()
        except TimeoutError as err:
            msg = f"Timeout during {operation}"
            raise JumboTimeoutError(msg) from err
        except ClientError as err:
            msg = f"Error during {operation}"
            raise JumboConnectionError(msg) from err

        if response.status == 401:
            msg = f"Jumbo rejected the session during {operation}"
            raise JumboAuthenticationError(msg)
        if response.status >= 500 or response.status == 429:
            msg = f"Error {response.status} during {operation}"
            raise JumboConnectionError(msg)
        try:
            result = orjson.loads(body)
        except orjson.JSONDecodeError as err:
            msg = f"Unexpected response during {operation}"
            raise JumboResponseError(msg) from err
        if _is_unauthenticated(result.get("errors")):
            msg = f"Jumbo rejected the session during {operation}"
            raise JumboAuthenticationError(msg)
        if result.get("errors") or not isinstance(result.get("data"), dict):
            msg = f"Jumbo answered {operation} with errors: {result.get('errors')}"
            raise JumboResponseError(msg, errors=result.get("errors"))
        data: dict[str, Any] = result["data"]
        return data

    async def close(self) -> None:
        """Close open client session."""
        if self._session and self._close_session:
            await self._session.close()

    async def __aenter__(self) -> Self:
        """Async enter.

        Returns
        -------
            The Jumbo object.

        """
        return self

    async def __aexit__(self, *_exc_info: object) -> None:
        """Async exit.

        Args:
        ----
            _exc_info: Exec type.

        """
        await self.close()
