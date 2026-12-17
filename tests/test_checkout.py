"""Tests for the checkout and for changing placed orders with the Jumbo client."""

import json
from decimal import Decimal
from typing import TYPE_CHECKING, Any

import pytest
from aiohttp import ClientSession
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from syrupy.assertion import SnapshotAssertion

from aiojumbo import JumboBasketError, JumboResponseError, Tokens
from aiojumbo.endpoints.checkout import CheckoutMixin
from aiojumbo.exceptions import JumboCheckoutError
from aiojumbo.models.basket import BasketType
from aiojumbo.models.checkout import CheckoutErrorReason
from aiojumbo.models.common import Money
from aiojumbo.models.orders import FulfilmentType

from . import load_fixtures

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

HOST = "www.jumbo.com"
PATH = "/api/graphql"
ORDER_ID = 1234567
START = "2026-12-23T17:00:00.000Z"
END = "2026-12-23T18:00:00.000Z"
OPERATIONS = {
    "CheckoutRetrieveSession": ("mutation", "checkout"),
    "CheckoutSaveAddress": ("mutation", "checkout"),
    "CheckoutCheckPostalCode": ("query", "checkout"),
    "CheckoutSaveFulfilmentType": ("mutation", "checkout"),
    "CheckoutStores": ("query", "checkout"),
    "StoresByCoordinates": ("query", "checkout"),
    "CheckoutSetStore": ("mutation", "checkout"),
    "ReserveCheckoutDeliveryPeriod": ("mutation", "checkout"),
    "CheckoutSetPrereservedDeliveryPeriod": ("mutation", "checkout"),
    "CheckoutSaveVoucherCodes": ("mutation", "checkout"),
    "CheckoutRemoveVoucherCodes": ("mutation", "checkout"),
    "DeleteCheckoutSession": ("mutation", "checkout"),
    "PlaceOrder": ("mutation", "checkout"),
    "OrderCancel": ("mutation", "orders"),
    "BasketPageSaveBasket": ("mutation", "basket"),
    "EmptyBasket": ("mutation", "basket"),
    "CheckoutOrderSession": ("query", "orders"),
    "CheckoutOrderSessionDeliveryPeriods": ("query", "orders"),
    "SaveStoreToCheckoutOrderSession": ("mutation", "orders"),
    "ReserveCheckoutOrderDeliveryPeriod": ("mutation", "orders"),
    "CheckoutUpdateOrder": ("mutation", "orders"),
    "OrderPagesSaveOrder": ("mutation", "orders"),
}


def _fixture(name: str) -> dict[str, Any]:
    result: dict[str, Any] = json.loads(load_fixtures(name))
    return result


def _session(field: str, fixture: str = "checkout_session.json") -> dict[str, Any]:
    return {"data": {field: {"session": _fixture(fixture)}}}


def _upstream_error(message: str) -> dict[str, Any]:
    return {
        "errors": [{"message": "500: Internal Server Error", "extensions": {"response": {"status": 500, "body": {"message": message}}}}],
        "data": None,
    }


def _capture(requests: list[dict[str, Any]], response: dict[str, Any]) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return Response(status=200, content_type="application/json", text=json.dumps(response))

    return handler


@pytest.fixture(name="checkout_client")
async def checkout_client_fixture(tokens: Tokens) -> AsyncGenerator[CheckoutMixin]:
    """Return a logged-in client with the checkout part of the API."""
    async with ClientSession() as session, CheckoutMixin(tokens, session=session) as client:
        yield client


@pytest.mark.parametrize(
    ("method", "args", "response", "operation", "variables"),
    [
        pytest.param(
            "retrieve_checkout_session",
            (),
            _session("createCheckoutSession"),
            "CheckoutRetrieveSession",
            {"input": {"autofillSession": True}},
            id="retrieve_session",
        ),
        pytest.param(
            "set_checkout_address",
            ("1234 ab", 12, "Voorbeeldstraat", "Voorbeeldstad", "a"),
            {"data": {"saveAddressToCheckoutSession": {"address": _fixture("checkout_session.json")["deliveryAddress"]}}},
            "CheckoutSaveAddress",
            {"input": {"postalCode": "1234AB", "houseNumber": "12", "addition": "A", "street": "Voorbeeldstraat", "city": "Voorbeeldstad"}},
            id="address",
        ),
        pytest.param(
            "set_checkout_address",
            ("1234AB", "12", "Voorbeeldstraat", "Voorbeeldstad"),
            {"data": {"saveAddressToCheckoutSession": {"address": _fixture("checkout_session.json")["deliveryAddress"]}}},
            "CheckoutSaveAddress",
            {"input": {"postalCode": "1234AB", "houseNumber": "12", "addition": "", "street": "Voorbeeldstraat", "city": "Voorbeeldstad"}},
            id="address_without_addition",
        ),
        pytest.param(
            "set_fulfilment_type",
            (FulfilmentType.COLLECTION,),
            {"data": {"saveFulfilmentTypeToCheckoutSession": {"fulfilmentType": "COLLECTION"}}},
            "CheckoutSaveFulfilmentType",
            {"input": {"fulfilmentType": "COLLECTION"}},
            id="fulfilment_type",
        ),
        pytest.param(
            "get_checkout_stores",
            ("2026-12-23", "1234AB"),
            _fixture("checkout_stores.json"),
            "CheckoutStores",
            {"input": {"deliveryDate": "2026-12-23", "fulfilmentType": "HOME_DELIVERY", "postalCode": "1234AB"}},
            id="stores",
        ),
        pytest.param(
            "get_checkout_stores",
            ("2026-12-24", "1234AB"),
            {"data": {"checkoutStores": []}},
            "CheckoutStores",
            {"input": {"deliveryDate": "2026-12-24", "fulfilmentType": "HOME_DELIVERY", "postalCode": "1234AB"}},
            id="no_stores",
        ),
        pytest.param(
            "set_checkout_store",
            ("3605",),
            _session("saveStoreToCheckoutSession"),
            "CheckoutSetStore",
            {"input": {"storeId": "3605"}},
            id="store",
        ),
        pytest.param(
            "reserve_delivery_period",
            (START, END),
            _session("reserveCheckoutDeliveryPeriod"),
            "ReserveCheckoutDeliveryPeriod",
            {"input": {"startDateTime": START, "endDateTime": END}},
            id="reserve",
        ),
        pytest.param(
            "set_prereserved_delivery_period",
            ("res-open", "3605"),
            _session("setCheckoutPrereservedDeliveryPeriod"),
            "CheckoutSetPrereservedDeliveryPeriod",
            {"input": {"reservationId": "res-open", "storeId": "3605"}},
            id="prereserved",
        ),
        pytest.param(
            "set_voucher_codes",
            (["CODE"],),
            {"data": {"saveVoucherCodesToCheckoutSession": {"voucherCodes": ["OLD", "CODE"]}}},
            "CheckoutSaveVoucherCodes",
            {"input": {"voucherCodes": ["CODE"]}},
            id="save_vouchers",
        ),
        pytest.param(
            "remove_voucher_codes",
            (["CODE"],),
            {"data": {"removeVoucherCodesFromCheckoutSession": {"voucherCodes": ["OLD"]}}},
            "CheckoutRemoveVoucherCodes",
            {"input": {"voucherCodes": ["CODE"]}},
            id="remove_vouchers",
        ),
        pytest.param(
            "delete_checkout_session",
            (),
            {"data": {"deleteCheckoutSession": {"deleted": True}}},
            "DeleteCheckoutSession",
            {},
            id="delete_session",
        ),
        pytest.param(
            "place_order",
            (),
            _fixture("checkout_place_order.json"),
            "PlaceOrder",
            {"input": {"orderChannel": "MOBILE_WEB"}},
            id="place_order",
        ),
        pytest.param(
            "cancel_order",
            (str(ORDER_ID),),
            {"data": {"orderCancel": {"success": True, "error": None}}},
            "OrderCancel",
            {"input": {"orderId": ORDER_ID}},
            id="cancel",
        ),
        pytest.param(
            "save_order_amendment",
            (),
            {"data": {"saveAmendOrderBasket": {"succeeded": True}}},
            "BasketPageSaveBasket",
            {"orderChannel": "MOBILE_WEB"},
            id="save_amendment",
        ),
        pytest.param(
            "discard_order_amendment",
            (),
            {"data": {"emptyBasket": {"succeeded": True}}},
            "EmptyBasket",
            {"type": "AMENDORDER"},
            id="discard_amendment",
        ),
        pytest.param(
            "get_order_checkout_session",
            (ORDER_ID,),
            {"data": {"checkoutOrderSession": _fixture("checkout_order_session.json")}},
            "CheckoutOrderSession",
            {"orderId": ORDER_ID},
            id="order_session",
        ),
        pytest.param(
            "get_order_checkout_session",
            (ORDER_ID,),
            {"data": {"checkoutOrderSession": None}},
            "CheckoutOrderSession",
            {"orderId": ORDER_ID},
            id="no_order_session",
        ),
        pytest.param(
            "get_order_delivery_periods",
            (ORDER_ID,),
            _fixture("checkout_order_delivery_periods.json"),
            "CheckoutOrderSessionDeliveryPeriods",
            {"orderId": ORDER_ID},
            id="order_delivery_periods",
        ),
        pytest.param(
            "set_order_store",
            (ORDER_ID, "3605"),
            {"data": {"saveStoreToCheckoutOrderSession": {"session": {"collectionStoreV2": None, "homeDeliveryStoreV2": {"storeId": "3605"}}}}},
            "SaveStoreToCheckoutOrderSession",
            {"input": {"storeId": "3605", "orderId": ORDER_ID}},
            id="order_store",
        ),
        pytest.param(
            "reserve_order_delivery_period",
            (ORDER_ID, START, END),
            _session("reserveCheckoutOrderDeliveryPeriod", "checkout_order_session.json"),
            "ReserveCheckoutOrderDeliveryPeriod",
            {"input": {"orderId": ORDER_ID, "startDateTime": START, "endDateTime": END}},
            id="order_reserve",
        ),
        pytest.param(
            "update_order",
            (ORDER_ID,),
            {"data": {"checkoutUpdateOrder": {"orderId": ORDER_ID}}},
            "CheckoutUpdateOrder",
            {"input": {"orderId": ORDER_ID, "orderChannel": "MOBILE_WEB"}},
            id="update_order",
        ),
        pytest.param(
            "add_order_voucher_codes",
            (ORDER_ID, ["CODE"]),
            {"data": {"saveOrder": {"orderId": ORDER_ID}}},
            "OrderPagesSaveOrder",
            {"input": {"orderId": ORDER_ID, "orderChannel": "WEB", "updates": [{"op": "ADD", "path": "VOUCHER_CODES", "voucherCodes": ["CODE"]}]}},
            id="order_add_vouchers",
        ),
        pytest.param(
            "remove_order_voucher_codes",
            (ORDER_ID, ["CODE"]),
            {"data": {"saveOrder": {"orderId": ORDER_ID}}},
            "OrderPagesSaveOrder",
            {
                "input": {
                    "orderId": ORDER_ID,
                    "orderChannel": "MOBILE_WEB",
                    "updates": [{"op": "REMOVE", "path": "VOUCHER_CODES", "voucherCodes": ["CODE"]}],
                }
            },
            id="order_remove_vouchers",
        ),
    ],
)
async def test_operations(
    aresponses: ResponsesMockServer,
    checkout_client: CheckoutMixin,
    snapshot: SnapshotAssertion,
    method: str,
    args: tuple[Any, ...],
    response: dict[str, Any],
    operation: str,
    variables: dict[str, Any],
) -> None:
    """Test the operations send what the Jumbo app sends and return models."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, response))
    result = await getattr(checkout_client, method)(*args)

    assert result == snapshot
    assert requests[0]["body"]["operationName"] == operation
    kind, domain = OPERATIONS[operation]
    assert requests[0]["body"]["query"].startswith(f"{kind} {operation}")
    assert requests[0]["body"]["variables"] == variables
    assert requests[0]["headers"]["x-source"] == f"JUMBO_MOBILE-{domain}"
    assert requests[0]["headers"]["Authorization"] == "Bearer access"


@pytest.mark.parametrize(
    ("method", "args", "response", "operation", "variables"),
    [
        pytest.param(
            "check_postal_code",
            ("1234AB",),
            {"data": {"checkPostalCode": {"homeDeliveryAvailable": True}}},
            "CheckoutCheckPostalCode",
            {"postalCode": "1234AB"},
            id="postal_code",
        ),
        pytest.param(
            "get_pickup_stores",
            (52.1, "5.1"),
            _fixture("checkout_pickup_stores.json"),
            "StoresByCoordinates",
            {"input": {"latitude": "52.1", "longitude": "5.1", "locationTypes": ["PICK_UP_POINT", "SUPERMARKET_PICK_UP_POINT"]}},
            id="pickup_stores",
        ),
    ],
)
async def test_lookups_without_login(
    aresponses: ResponsesMockServer,
    method: str,
    args: tuple[Any, ...],
    response: dict[str, Any],
    operation: str,
    variables: dict[str, Any],
    snapshot: SnapshotAssertion,
) -> None:
    """Test the lookups that Jumbo answers without a login."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, response))
    async with CheckoutMixin() as client:
        result = await getattr(client, method)(*args)

    assert result == snapshot
    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["variables"] == variables
    assert "Authorization" not in requests[0]["headers"]


@pytest.mark.parametrize("include_basket", [True, False])
async def test_start_order_amendment(aresponses: ResponsesMockServer, checkout_client: CheckoutMixin, include_basket: bool) -> None:
    """Test starting to change the products of an order gives the basket of that order."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, _fixture("checkout_amend_basket.json")))
    basket = await checkout_client.start_order_amendment(ORDER_ID, include_ecommerce_basket=include_basket)

    assert basket.type == BasketType.AMEND_ORDER
    assert len(basket.lines) == 1
    assert requests[0]["body"]["operationName"] == "CreateBasket"
    assert requests[0]["body"]["variables"] == {
        "input": {"orderId": ORDER_ID, "includeEcommerceBasket": include_basket},
        "orderChannel": "MOBILE_WEB",
        "customerId": "12345",
    }
    assert requests[0]["headers"]["x-source"] == "JUMBO_MOBILE-basket"


async def test_cancel_order_header(aresponses: ResponsesMockServer, checkout_client: CheckoutMixin) -> None:
    """Test cancelling sends the extra header of the Jumbo app."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, {"data": {"orderCancel": {"success": True, "error": None}}}))
    await checkout_client.cancel_order(ORDER_ID)

    assert requests[0]["headers"]["jmb-order-channel"] == "MOBILE_WEB"


async def test_basket_for_checkout(aresponses: ResponsesMockServer, checkout_client: CheckoutMixin) -> None:
    """Test the basket is calculated with the shipping costs of the slot and the voucher codes."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, _fixture("active_basket.json")))
    await checkout_client.get_basket(shipping_costs=Money(amount=Decimal("5.95"), currency="EUR"), voucher_codes=["CODE"])

    assert requests[0]["body"]["variables"] == {
        "orderChannel": "MOBILE_WEB",
        "customerId": "12345",
        "shippingCosts": {"amount": "5.95", "currency": "EUR"},
        "voucherCodes": ["CODE"],
    }


@pytest.mark.parametrize(
    ("method", "args", "response", "reason", "message"),
    [
        pytest.param(
            "cancel_order",
            (ORDER_ID,),
            {"data": {"orderCancel": {"success": False, "error": {"errorMessage": "Too late", "reason": "ORDER_PAST_CUTOFF"}}}},
            CheckoutErrorReason.ORDER_PAST_CUTOFF,
            "Too late",
            id="cancel_past_cutoff",
        ),
        pytest.param(
            "cancel_order",
            (ORDER_ID,),
            {"data": {"orderCancel": {"success": False, "error": None}}},
            None,
            None,
            id="cancel_without_reason",
        ),
        pytest.param(
            "save_order_amendment",
            (),
            {"data": {"saveAmendOrderBasket": {"reason": "MOV_NOT_REACHED", "errorMessage": "Below the minimum"}}},
            CheckoutErrorReason.MOV_NOT_REACHED,
            "Below the minimum",
            id="save_below_minimum",
        ),
        pytest.param(
            "save_order_amendment",
            (),
            {"data": {"saveAmendOrderBasket": {"succeeded": False}}},
            None,
            None,
            id="save_not_succeeded",
        ),
        pytest.param(
            "reserve_delivery_period",
            (START, END),
            _upstream_error("Reservation failed with status 409"),
            CheckoutErrorReason.RESERVATION_FAILED,
            "Reservation failed with status 409",
            id="slot_full",
        ),
        pytest.param(
            "reserve_order_delivery_period",
            (ORDER_ID, START, END),
            _upstream_error("Reservation failed with status 409"),
            CheckoutErrorReason.RESERVATION_FAILED,
            "Reservation failed with status 409",
            id="order_slot_full",
        ),
        pytest.param(
            "place_order",
            (),
            _upstream_error("Reservation expired for customer 12345"),
            CheckoutErrorReason.RESERVATION_EXPIRED,
            "Reservation expired for customer 12345",
            id="reservation_expired",
        ),
        pytest.param(
            "update_order",
            (ORDER_ID,),
            _upstream_error("Could not confirm reservation res-open"),
            CheckoutErrorReason.RESERVATION_EXPIRED,
            "Could not confirm reservation res-open",
            id="reservation_not_confirmed",
        ),
        pytest.param(
            "place_order",
            (),
            _upstream_error("Customer type B2X is not yet supported"),
            CheckoutErrorReason.CUSTOMER_NOT_SUPPORTED,
            "Customer type B2X is not yet supported",
            id="customer_not_supported",
        ),
        pytest.param(
            "place_order",
            (),
            _upstream_error("Creditworthiness check failed for customer 12345"),
            CheckoutErrorReason.CREDIT_WORTHINESS_FAILED,
            "Creditworthiness check failed for customer 12345",
            id="credit_check_failed",
        ),
        pytest.param("place_order", (), _upstream_error("Something else"), None, "Something else", id="unknown_message"),
    ],
)
async def test_checkout_errors(
    aresponses: ResponsesMockServer,
    checkout_client: CheckoutMixin,
    method: str,
    args: tuple[Any, ...],
    response: dict[str, Any],
    reason: str | None,
    message: str | None,
) -> None:
    """Test Jumbo rejecting a step gives the reason and the message."""
    aresponses.add(HOST, PATH, "POST", _capture([], response))
    with pytest.raises(JumboCheckoutError) as err:
        await getattr(checkout_client, method)(*args)

    assert err.value.reason == reason
    assert err.value.message == message


async def test_start_order_amendment_error(aresponses: ResponsesMockServer, checkout_client: CheckoutMixin) -> None:
    """Test Jumbo refusing to start changing an order."""
    error = {"reason": "AMEND_ORDER_BASKET_EXISTS", "errorMessage": "Already amending"}
    aresponses.add(HOST, PATH, "POST", _capture([], {"data": {"createAmendOrderBasket": error}}))
    with pytest.raises(JumboCheckoutError, match="AMEND_ORDER_BASKET_EXISTS: Already amending") as err:
        await checkout_client.start_order_amendment(ORDER_ID, include_ecommerce_basket=False)

    assert err.value.reason == CheckoutErrorReason.AMEND_ORDER_BASKET_EXISTS


async def test_spend_limit_exceeded(aresponses: ResponsesMockServer, checkout_client: CheckoutMixin) -> None:
    """Test saving an amendment over the spend limit of a business account."""
    error = {
        "reason": "CREDIT_WORTHINESS_EXCEEDED",
        "errorMessage": "Over the limit",
        "spendLimit": {"amount": "500.00", "currency": "EUR"},
        "exceededAmount": {"amount": "12.50", "currency": "EUR"},
    }
    aresponses.add(HOST, PATH, "POST", _capture([], {"data": {"saveAmendOrderBasket": error}}))
    with pytest.raises(JumboCheckoutError, match="CREDIT_WORTHINESS_EXCEEDED: Over the limit") as err:
        await checkout_client.save_order_amendment()

    assert err.value.spend_limit == Money(amount=Decimal("500.00"), currency="EUR")
    assert err.value.exceeded_amount == Money(amount=Decimal("12.50"), currency="EUR")


async def test_other_graphql_error(aresponses: ResponsesMockServer, checkout_client: CheckoutMixin) -> None:
    """Test an error that is not from the checkout stays a response error, with the errors of Jumbo."""
    errors = [{"message": "Cannot query field"}]
    aresponses.add(HOST, PATH, "POST", _capture([], {"errors": errors, "data": None}))
    with pytest.raises(JumboResponseError, match="Cannot query field") as err:
        await checkout_client.place_order()

    assert err.value.errors == errors


async def test_discard_order_amendment_error(aresponses: ResponsesMockServer, checkout_client: CheckoutMixin) -> None:
    """Test Jumbo refusing to drop the changes to an order."""
    aresponses.add(HOST, PATH, "POST", _capture([], {"data": {"emptyBasket": {"reason": "BASKET_NOT_FOUND", "errorMessage": "No basket"}}}))
    with pytest.raises(JumboBasketError, match="BASKET_NOT_FOUND: No basket"):
        await checkout_client.discard_order_amendment()
