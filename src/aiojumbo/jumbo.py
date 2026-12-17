"""Asynchronous Python client for Jumbo."""

import asyncio
import time
from typing import TYPE_CHECKING, Any, Self

import orjson
from aiohttp import ClientError, ClientSession, ClientTimeout

from aiojumbo import queries
from aiojumbo.auth import async_refresh_tokens
from aiojumbo.const import CLIENT_NAME, CLIENT_VERSION, GRAPHQL_URL, ORDER_CHANNEL, TOKEN_EXPIRY_MARGIN, USER_AGENT
from aiojumbo.exceptions import JumboAuthenticationError, JumboBasketError, JumboConnectionError, JumboResponseError, JumboTimeoutError
from aiojumbo.models import Basket, BasketType, Product, SearchResult, Tokens

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable


class Jumbo:
    """Client for the Jumbo API."""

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

    async def _graphql(self, domain: str, operation: str, query: str, variables: dict[str, Any], *, authenticated: bool) -> dict[str, Any]:
        """Run a GraphQL operation and return its data."""
        source = f"{CLIENT_NAME}-{domain}"
        headers = {"User-Agent": USER_AGENT, "apollographql-client-name": source, "apollographql-client-version": CLIENT_VERSION, "x-source": source}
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
        if result.get("errors") or not isinstance(result.get("data"), dict):
            msg = f"Jumbo answered {operation} with errors: {result.get('errors')}"
            raise JumboResponseError(msg)
        data: dict[str, Any] = result["data"]
        return data

    async def search_products(self, terms: str, *, limit: int = 10) -> SearchResult:
        """Search products by keyword. A barcode (EAN) as search term finds the product that carries it."""
        data = await self._graphql(
            "search",
            "SearchProductsByKeyword",
            queries.SEARCH_PRODUCTS,
            {"input": {"searchType": "keyword", "searchTerms": terms, "limit": limit}},
            authenticated=False,
        )
        return SearchResult.from_dict(data["searchProducts"])

    async def find_product(self, terms: str) -> Product | None:
        """Return the first product for a keyword or barcode that can be ordered."""
        result = await self.search_products(terms)
        return next((product for product in result.products if product.orderable), None)

    def _basket_variables(self) -> dict[str, Any]:
        return {
            "orderChannel": ORDER_CHANNEL,
            "customerId": self.tokens.customer_id if self.tokens else None,
            "shippingCosts": None,
            "voucherCodes": [],
        }

    async def _basket_mutation(self, operation: str, query: str, field: str, mutation_input: dict[str, Any]) -> Basket:
        data = await self._graphql("basket", operation, query, {"input": mutation_input, **self._basket_variables()}, authenticated=True)
        result = data[field]
        if "id" not in result:
            raise JumboBasketError(result.get("reason"), result.get("errorMessage"))
        return Basket.from_dict(result)

    async def get_basket(self) -> Basket:
        """Return the active basket."""
        data = await self._graphql("basket", "ActiveBasket", queries.ACTIVE_BASKET, self._basket_variables(), authenticated=True)
        result = data["activeBasket"]
        if "basket" not in result:
            raise JumboBasketError(result.get("reason"), result.get("errorMessage"))
        return Basket.from_dict(result["basket"])

    async def add_to_basket(self, sku: str, quantity: int = 1, *, basket_type: BasketType = BasketType.ECOMMERCE) -> Basket:
        """Add a product to the basket as a new line and return the basket.

        Use `set_basket_quantity` for a product that may already be in the basket.
        """
        return await self._basket_mutation(
            "AddBasketItems", queries.ADD_BASKET_LINES, "addBasketLines", {"lines": [{"sku": sku, "quantity": quantity}], "type": basket_type}
        )

    async def update_basket_line(self, line_id: str, quantity: int, *, basket_type: BasketType = BasketType.ECOMMERCE) -> Basket:
        """Set the quantity of a basket line and return the basket."""
        return await self._basket_mutation(
            "UpdateBasketItem", queries.UPDATE_BASKET_LINE, "updateBasketLineQuantity", {"id": line_id, "quantity": quantity, "type": basket_type}
        )

    async def remove_basket_lines(self, line_ids: list[str], *, basket_type: BasketType = BasketType.ECOMMERCE) -> Basket:
        """Remove lines from the basket and return the basket."""
        return await self._basket_mutation(
            "RemoveBasketItems", queries.REMOVE_BASKET_LINES, "removeBasketLines", {"ids": line_ids, "type": basket_type}
        )

    async def set_basket_quantity(self, sku: str, quantity: int) -> Basket:
        """Set how many of a product are in the basket, the way the Jumbo app does, and return the basket.

        Adds the product, changes the quantity of its line, or removes the line when the quantity is 0.
        """
        basket = await self.get_basket()
        line = basket.line_for_sku(sku)
        if line is None:
            return basket if quantity == 0 else await self.add_to_basket(sku, quantity)
        if quantity == 0:
            return await self.remove_basket_lines([line.id])
        return await self.update_basket_line(line.id, quantity)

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
