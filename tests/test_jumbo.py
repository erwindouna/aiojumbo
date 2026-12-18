"""Tests for the Jumbo client."""

import asyncio
import json
import time
from typing import Any
from unittest.mock import patch

import pytest
from aiohttp import ClientError, ClientSession
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from syrupy.assertion import SnapshotAssertion

from aiojumbo import (
    BasketType,
    Jumbo,
    JumboAuthenticationError,
    JumboBasketError,
    JumboConnectionError,
    JumboError,
    JumboResponseError,
    JumboTimeoutError,
    NewBasketLine,
    Tokens,
)

from . import load_fixtures

HOST = "www.jumbo.com"
PATH = "/api/graphql"
SKU = "305425PAK"


def _json(text: str, status: int = 200) -> Response:
    return Response(status=status, content_type="application/json", text=text)


def _capture(requests: list[dict[str, Any]], fixture: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(load_fixtures(fixture))

    return handler


async def test_find_product(aresponses: ResponsesMockServer) -> None:
    """Test the first product that can be ordered is returned."""
    result = json.loads(load_fixtures("search_products.json"))
    result["data"]["searchProducts"]["products"][0]["assortmentEligibility"]["orderable"] = False
    aresponses.add(HOST, PATH, "POST", _json(json.dumps(result)))
    async with Jumbo() as jumbo:
        product = await jumbo.find_product("8718452000000")

    assert product is not None
    assert product.sku == result["data"]["searchProducts"]["products"][1]["sku"]


async def test_find_product_no_result(aresponses: ResponsesMockServer) -> None:
    """Test a search without results."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"searchProducts": {"count": 0, "products": []}}}'))
    async with Jumbo() as jumbo:
        assert await jumbo.find_product("nothing") is None


async def test_get_basket(aresponses: ResponsesMockServer, jumbo_client: Jumbo, snapshot: SnapshotAssertion) -> None:
    """Test getting the basket."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "active_basket.json"))
    basket = await jumbo_client.get_basket()

    assert basket == snapshot
    assert requests[0]["headers"]["Authorization"] == "Bearer access"
    assert requests[0]["headers"]["x-source"] == "JUMBO_MOBILE-basket"
    assert requests[0]["body"]["variables"] == {"orderChannel": "MOBILE_WEB", "customerId": "12345", "shippingCosts": None, "voucherCodes": []}


@pytest.mark.parametrize(
    ("method", "args", "fixture", "operation", "expected_input"),
    [
        pytest.param(
            "add_to_basket",
            (SKU, 2),
            "add_basket_lines.json",
            "AddBasketItems",
            {"lines": [{"sku": SKU, "quantity": 2}], "type": "ECOMMERCE"},
            id="add",
        ),
        pytest.param(
            "add_basket_lines",
            ([NewBasketLine(sku=SKU, quantity=2), NewBasketLine(sku="498518PAK")],),
            "add_basket_lines.json",
            "AddBasketItems",
            {"lines": [{"sku": SKU, "quantity": 2}, {"sku": "498518PAK", "quantity": 1}], "type": "ECOMMERCE"},
            id="add_lines",
        ),
        pytest.param(
            "update_basket_line",
            ("line-1", 3),
            "update_basket_line.json",
            "UpdateBasketItem",
            {"id": "line-1", "quantity": 3, "type": "ECOMMERCE"},
            id="update",
        ),
        pytest.param(
            "remove_basket_lines",
            (["line-1"],),
            "remove_basket_lines.json",
            "RemoveBasketItems",
            {"ids": ["line-1"], "type": "ECOMMERCE"},
            id="remove",
        ),
        pytest.param(
            "swap_basket_line",
            ("line-1", "751918PAK"),
            "swap_basket_line.json",
            "SwapBasketItem",
            {"lineId": "line-1", "newItem": {"sku": "751918PAK", "quantity": 1}, "type": "ECOMMERCE"},
            id="swap",
        ),
    ],
)
async def test_basket_mutations(
    aresponses: ResponsesMockServer,
    jumbo_client: Jumbo,
    snapshot: SnapshotAssertion,
    method: str,
    args: tuple[Any, ...],
    fixture: str,
    operation: str,
    expected_input: dict[str, Any],
) -> None:
    """Test changing the basket."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, fixture))
    basket = await getattr(jumbo_client, method)(*args, basket_type=BasketType.ECOMMERCE)

    assert basket == snapshot
    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["variables"]["input"] == expected_input


async def test_add_basket_lines_without_lines(aresponses: ResponsesMockServer, jumbo_client: Jumbo) -> None:
    """Test adding no lines is refused before a request is made."""
    with pytest.raises(ValueError, match="at least one line"):
        await jumbo_client.add_basket_lines([])

    aresponses.assert_plan_strictly_followed()


@pytest.mark.parametrize(
    ("sku", "quantity", "fixture", "operation"),
    [
        pytest.param("498518PAK", 1, "add_basket_lines.json", "AddBasketItems", id="add"),
        pytest.param(SKU, 3, "update_basket_line.json", "UpdateBasketItem", id="update"),
        pytest.param(SKU, 0, "remove_basket_lines.json", "RemoveBasketItems", id="remove"),
    ],
)
async def test_set_basket_quantity(
    aresponses: ResponsesMockServer, jumbo_client: Jumbo, sku: str, quantity: int, fixture: str, operation: str
) -> None:
    """Test setting a quantity picks the mutation the Jumbo app would use."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "active_basket.json"))
    aresponses.add(HOST, PATH, "POST", _capture(requests, fixture))
    await jumbo_client.set_basket_quantity(sku, quantity)

    assert [request["body"]["operationName"] for request in requests] == ["ActiveBasket", operation]


async def test_set_basket_quantity_nothing_to_remove(aresponses: ResponsesMockServer, jumbo_client: Jumbo) -> None:
    """Test removing a product that is not in the basket changes nothing."""
    aresponses.add(HOST, PATH, "POST", _json(load_fixtures("active_basket.json")))
    basket = await jumbo_client.set_basket_quantity("498518PAK", 0)

    assert len(basket.lines) == 1
    aresponses.assert_plan_strictly_followed()


@pytest.mark.parametrize(
    ("method", "args", "field"),
    [
        pytest.param("get_basket", (), "activeBasket", id="get"),
        pytest.param("add_to_basket", (SKU,), "addBasketLines", id="add"),
        pytest.param("swap_basket_line", ("line-1", SKU), "swapBasketLine", id="swap"),
    ],
)
async def test_basket_error(aresponses: ResponsesMockServer, jumbo_client: Jumbo, method: str, args: tuple[Any, ...], field: str) -> None:
    """Test Jumbo rejecting a basket operation."""
    aresponses.add(HOST, PATH, "POST", _json(json.dumps({"data": {field: {"reason": "INVALID_INPUT", "errorMessage": "Unknown SKU"}}})))
    with pytest.raises(JumboBasketError, match="INVALID_INPUT: Unknown SKU") as err:
        await getattr(jumbo_client, method)(*args)

    assert err.value.reason == "INVALID_INPUT"
    assert err.value.message == "Unknown SKU"


@pytest.mark.parametrize(
    ("response", "error"),
    [
        pytest.param(_json("{}", status=401), JumboAuthenticationError, id="unauthorized"),
        pytest.param(_json("{}", status=429), JumboConnectionError, id="rate_limited"),
        pytest.param(_json("{}", status=503), JumboConnectionError, id="server_error"),
        pytest.param(Response(status=200, text="<html>"), JumboResponseError, id="no_json"),
        pytest.param(_json('{"errors": [{"message": "Cannot query field"}], "data": null}'), JumboResponseError, id="graphql_errors"),
        pytest.param(_json('{"data": null}'), JumboResponseError, id="no_data"),
        pytest.param(_json(load_fixtures("unauthenticated.json")), JumboAuthenticationError, id="service_unauthenticated"),
    ],
)
async def test_request_errors(aresponses: ResponsesMockServer, jumbo_client: Jumbo, response: Response, error: type[JumboError]) -> None:
    """Test the errors of the API."""
    aresponses.add(HOST, PATH, "POST", response)
    with pytest.raises(error):
        await jumbo_client.get_basket()


@pytest.mark.parametrize(
    ("side_effect", "error"),
    [pytest.param(TimeoutError, JumboTimeoutError, id="timeout"), pytest.param(ClientError, JumboConnectionError, id="client_error")],
)
async def test_connection_errors(jumbo_client: Jumbo, side_effect: type[Exception], error: type[JumboError]) -> None:
    """Test connection problems."""
    with patch.object(ClientSession, "post", side_effect=side_effect), pytest.raises(error):
        await jumbo_client.get_basket()


async def test_not_logged_in() -> None:
    """Test the basket needs a login."""
    async with Jumbo() as jumbo:
        with pytest.raises(JumboAuthenticationError, match="Not logged in"):
            await jumbo.get_basket()


async def test_token_refresh(aresponses: ResponsesMockServer, tokens: Tokens) -> None:
    """Test an expiring token is refreshed once, also for requests that run at the same time."""
    tokens.expires_at = time.time() + 10
    updates: list[Tokens] = []
    requests: list[dict[str, Any]] = []

    async def token_update(new_tokens: Tokens) -> None:
        updates.append(new_tokens)

    aresponses.add(
        "auth.jumbo.com",
        "/oauth/token",
        "POST",
        _json(json.dumps({"access_token": "new-access", "refresh_token": "rotated", "expires_in": 86400})),
    )
    aresponses.add(HOST, PATH, "POST", _capture(requests, "active_basket.json"), repeat=2)
    async with Jumbo(tokens, token_update_callback=token_update) as jumbo:
        await asyncio.gather(jumbo.get_basket(), jumbo.get_basket())

        assert jumbo.tokens is not None
        assert jumbo.tokens.refresh_token == "rotated"

    assert [update.refresh_token for update in updates] == ["rotated"]
    assert [request["headers"]["Authorization"] for request in requests] == ["Bearer new-access", "Bearer new-access"]
    aresponses.assert_plan_strictly_followed()


async def test_token_refresh_without_callback(aresponses: ResponsesMockServer, tokens: Tokens) -> None:
    """Test an expiring token is refreshed when nobody listens for new tokens."""
    tokens.expires_at = time.time() + 10
    aresponses.add("auth.jumbo.com", "/oauth/token", "POST", _json(json.dumps({"access_token": "new-access", "expires_in": 86400})))
    aresponses.add(HOST, PATH, "POST", _json(load_fixtures("active_basket.json")))
    async with Jumbo(tokens) as jumbo:
        await jumbo.get_basket()

        assert jumbo.tokens is not None
        assert jumbo.tokens.access_token == "new-access"
