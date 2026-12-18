"""Tests for the customer."""

from typing import Any

import pytest
from aiohttp import ClientSession
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from syrupy.assertion import SnapshotAssertion

from aiojumbo import JumboAuthenticationError, JumboResponseError, Tokens
from aiojumbo.endpoints.customer import CustomerMixin

from . import load_fixtures

HOST = "www.jumbo.com"
PATH = "/api/graphql"


def _json(text: str) -> Response:
    return Response(status=200, content_type="application/json", text=text)


def _capture(requests: list[dict[str, Any]], fixture: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(load_fixtures(fixture))

    return handler


def _capture_text(requests: list[dict[str, Any]], text: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(text)

    return handler


@pytest.mark.parametrize(
    ("method", "fixture", "domain", "operation", "variables"),
    [
        pytest.param("get_customer", "customer_details.json", "account", "CustomerDetails", {"customerId": "12345"}, id="customer"),
        pytest.param("get_profile", "customer_profile.json", "account", "GetProfile", {}, id="profile"),
        pytest.param("get_promotions", "customer_promotions.json", "promotion", "GetCustomerPromotions", {}, id="promotions"),
    ],
)
async def test_customer(
    aresponses: ResponsesMockServer,
    snapshot: SnapshotAssertion,
    tokens: Tokens,
    method: str,
    fixture: str,
    domain: str,
    operation: str,
    variables: dict[str, Any],
) -> None:
    """Test reading the customer."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, fixture))
    async with ClientSession() as session, CustomerMixin(tokens, session=session) as client:
        result = await getattr(client, method)()

    assert result == snapshot
    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["variables"] == variables
    assert requests[0]["headers"]["x-source"] == f"JUMBO_MOBILE-{domain}"
    assert requests[0]["headers"]["Authorization"] == "Bearer access"
    assert "@client" not in requests[0]["body"]["query"]


async def test_customer_properties(aresponses: ResponsesMockServer, tokens: Tokens) -> None:
    """Test the shortcuts on the customer."""
    aresponses.add(HOST, PATH, "POST", _json(load_fixtures("customer_details.json")))
    async with ClientSession() as session, CustomerMixin(tokens, session=session) as client:
        customer = await client.get_customer()

    assert customer.name is not None
    assert customer.name.last_name == "Tester"
    assert customer.email == "test@example.com"
    assert customer.home_store is not None
    assert customer.home_store.complex_number == "33001"


async def test_customer_without_details(aresponses: ResponsesMockServer, tokens: Tokens) -> None:
    """Test a customer for which Jumbo leaves out the details."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"customer": {"contactInformation": null, "customerPreference": null}}}'))
    async with ClientSession() as session, CustomerMixin(tokens, session=session) as client:
        customer = await client.get_customer()

    assert customer.name is None
    assert customer.email is None
    assert customer.home_store is None


@pytest.mark.parametrize(
    ("method", "field"),
    [pytest.param("get_customer", "customer", id="customer"), pytest.param("get_profile", "getProfile", id="profile")],
)
async def test_customer_missing(aresponses: ResponsesMockServer, tokens: Tokens, method: str, field: str) -> None:
    """Test Jumbo answering without the customer."""
    aresponses.add(HOST, PATH, "POST", _json(f'{{"data": {{"{field}": null}}}}'))
    async with ClientSession() as session, CustomerMixin(tokens, session=session) as client:
        with pytest.raises(JumboResponseError, match="Jumbo returned no"):
            await getattr(client, method)()


async def test_no_promotions(aresponses: ResponsesMockServer, tokens: Tokens) -> None:
    """Test a customer without personal promotions."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"getCustomerPromotions": null}}'))
    async with ClientSession() as session, CustomerMixin(tokens, session=session) as client:
        assert await client.get_promotions() == []


@pytest.mark.parametrize(
    ("response", "store_id"),
    [
        pytest.param('{"customerPreference": {"store": {"acquiringStore": {"sapId": "4735"}}}}', "4735", id="known"),
        pytest.param('{"customerPreference": {"store": {"acquiringStore": {"sapId": ""}}}}', None, id="empty"),
        pytest.param('{"customerPreference": {"store": {"acquiringStore": null}}}', None, id="no_store"),
        pytest.param('{"customerPreference": null}', None, id="no_preference"),
        pytest.param("null", None, id="no_customer"),
    ],
)
async def test_get_favorite_store_id(aresponses: ResponsesMockServer, tokens: Tokens, response: str, store_id: str | None) -> None:
    """Test reading the store id of the favourite store."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture_text(requests, f'{{"data": {{"customer": {response}}}}}'))
    async with ClientSession() as session, CustomerMixin(tokens, session=session) as client:
        assert await client.get_favorite_store_id() == store_id

    assert requests[0]["body"]["operationName"] == "CustomerFavoriteStore"
    assert requests[0]["body"]["variables"] == {"customerId": "12345"}
    assert requests[0]["headers"]["Authorization"] == "Bearer access"


@pytest.mark.parametrize("method", ["get_customer", "get_favorite_store_id", "get_profile", "get_promotions"])
async def test_not_logged_in(method: str) -> None:
    """Test the customer needs a login."""
    async with CustomerMixin() as client:
        with pytest.raises(JumboAuthenticationError, match="Not logged in"):
            await getattr(client, method)()
