"""Tests for the orders, delivery slots and receipts of the Jumbo client."""

import json
from typing import TYPE_CHECKING, Any

import pytest
from aiohttp import ClientSession
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from syrupy.assertion import SnapshotAssertion

from aiojumbo import JumboAuthenticationError, Tokens
from aiojumbo.endpoints.orders import OrdersMixin
from aiojumbo.models.orders import OrderStatusCategory

from . import load_fixtures

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

HOST = "www.jumbo.com"
PATH = "/api/graphql"
ORDER_ID = 1234567
DOMAINS = {
    "OrdersPageOrders": "orders",
    "RocOrders": "orders",
    "OrderPagesOrder": "orders",
    "GetEta": "orders",
    "BasketPageReservedDeliveryPeriods": "basket",
    "CheckoutSession": "checkout",
    "CheckoutDeliveryPeriods": "checkout",
    "OnlineOrdersAndStoreReceipts": "orders",
    "GetDigitalReceipt": "orders",
}


def _json(text: str) -> Response:
    return Response(status=200, content_type="application/json", text=text)


def _capture(requests: list[dict[str, Any]], fixture: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(load_fixtures(fixture))

    return handler


@pytest.fixture(name="orders_client")
async def orders_client_fixture(tokens: Tokens) -> AsyncGenerator[OrdersMixin]:
    """Return a logged-in client with the orders part of the API."""
    async with ClientSession() as session, OrdersMixin(tokens, session=session) as client:
        yield client


@pytest.mark.parametrize(
    ("method", "args", "fixture", "operation", "variables"),
    [
        pytest.param(
            "get_orders",
            (),
            "orders_list.json",
            "OrdersPageOrders",
            {"input": {"offset": 0, "limit": 5, "statusCategory": "OPEN", "direction": "ASC", "sortBy": "DELIVERY_DATE"}},
            id="orders_open",
        ),
        pytest.param(
            "get_orders",
            (OrderStatusCategory.PROCESSING,),
            "orders_list.json",
            "OrdersPageOrders",
            {"input": {"offset": 0, "limit": 5, "statusCategory": "PROCESSING", "direction": "DESC", "sortBy": "DELIVERY_DATE"}},
            id="orders_processing",
        ),
        pytest.param("get_next_orders", (), "orders_next.json", "RocOrders", {}, id="next_orders"),
        pytest.param("get_next_orders", (), "orders_next_none.json", "RocOrders", {}, id="next_orders_none"),
        pytest.param("get_order", (ORDER_ID,), "orders_order.json", "OrderPagesOrder", {"orderId": ORDER_ID}, id="order"),
        pytest.param("get_order", (str(ORDER_ID),), "orders_order.json", "OrderPagesOrder", {"orderId": ORDER_ID}, id="order_id_as_text"),
        pytest.param("get_order_eta", (ORDER_ID,), "orders_eta.json", "GetEta", {"orderId": str(ORDER_ID)}, id="eta"),
        pytest.param("get_order_eta", (ORDER_ID,), "orders_eta_error.json", "GetEta", {"orderId": str(ORDER_ID)}, id="eta_error"),
        pytest.param(
            "get_reserved_delivery_periods",
            (),
            "orders_reserved_delivery_periods.json",
            "BasketPageReservedDeliveryPeriods",
            {},
            id="reserved_delivery_periods",
        ),
        pytest.param("get_checkout_session", (), "orders_checkout_session.json", "CheckoutSession", {}, id="checkout_session"),
        pytest.param("get_delivery_periods", (), "orders_delivery_periods.json", "CheckoutDeliveryPeriods", {}, id="delivery_periods"),
        pytest.param(
            "get_orders_and_receipts",
            (),
            "orders_and_receipts.json",
            "OnlineOrdersAndStoreReceipts",
            {
                "ordersInput": {"offset": 0, "limit": 10, "direction": "DESC", "sortBy": "DELIVERY_DATE", "statusCategory": "CLOSED"},
                "page": 0,
                "pageSize": 10,
            },
            id="orders_and_receipts",
        ),
        pytest.param(
            "get_orders_and_receipts",
            (2,),
            "orders_and_receipts_empty.json",
            "OnlineOrdersAndStoreReceipts",
            {
                "ordersInput": {"offset": 20, "limit": 10, "direction": "DESC", "sortBy": "DELIVERY_DATE", "statusCategory": "CLOSED"},
                "page": 2,
                "pageSize": 10,
            },
            id="orders_and_receipts_page_without_results",
        ),
        pytest.param("get_receipt", ("tx-0001",), "orders_receipt.json", "GetDigitalReceipt", {"transactionId": "tx-0001"}, id="receipt"),
    ],
)
async def test_queries(
    aresponses: ResponsesMockServer,
    orders_client: OrdersMixin,
    snapshot: SnapshotAssertion,
    method: str,
    args: tuple[Any, ...],
    fixture: str,
    operation: str,
    variables: dict[str, Any],
) -> None:
    """Test the queries send what the Jumbo app sends and return models."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, fixture))
    result = await getattr(orders_client, method)(*args)

    assert result == snapshot
    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["query"].startswith(f"query {operation}")
    assert requests[0]["body"]["variables"] == variables
    assert requests[0]["headers"]["x-source"] == f"JUMBO_MOBILE-{DOMAINS[operation]}"
    assert requests[0]["headers"]["Authorization"] == "Bearer access"


@pytest.mark.parametrize(
    ("method", "args", "field"),
    [
        pytest.param("get_order", (ORDER_ID,), "order", id="order"),
        pytest.param("get_order_eta", (ORDER_ID,), "getEtaDeliveryWindow", id="eta"),
        pytest.param("get_checkout_session", (), "checkoutSession", id="checkout_session"),
        pytest.param("get_receipt", ("tx-0001",), "receipt", id="receipt"),
    ],
)
async def test_nothing_found(aresponses: ResponsesMockServer, orders_client: OrdersMixin, method: str, args: tuple[Any, ...], field: str) -> None:
    """Test Jumbo answering with null gives None."""
    aresponses.add(HOST, PATH, "POST", _json(json.dumps({"data": {field: None}})))

    assert await getattr(orders_client, method)(*args) is None


async def test_no_delivery_periods(aresponses: ResponsesMockServer, orders_client: OrdersMixin) -> None:
    """Test Jumbo answering with null for the delivery slots gives an empty list."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"checkoutDeliveryPeriods": null}}'))

    assert await orders_client.get_delivery_periods() == []


async def test_receipt_layout_untouched(aresponses: ResponsesMockServer, orders_client: OrdersMixin) -> None:
    """Test the print layout of a receipt is returned as Jumbo sends it."""
    fixture = load_fixtures("orders_receipt.json")
    aresponses.add(HOST, PATH, "POST", _json(fixture))
    receipt = await orders_client.get_receipt("tx-0001")

    assert receipt is not None
    assert receipt.receipt_image is not None
    assert receipt.receipt_image.image == json.loads(fixture)["data"]["receipt"]["receiptImage"]["image"]


async def test_not_logged_in() -> None:
    """Test orders need a login."""
    async with OrdersMixin() as client:
        with pytest.raises(JumboAuthenticationError, match="Not logged in"):
            await client.get_orders()
