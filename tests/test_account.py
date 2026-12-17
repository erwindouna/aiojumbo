"""Tests for changes to the Jumbo account."""

import json
from typing import TYPE_CHECKING, Any

import pytest
from aiohttp import ClientSession
from aiohttp.web import Request, Response

from aiojumbo.endpoints.account import AccountMixin
from aiojumbo.exceptions import JumboAuthenticationError, JumboResponseError
from aiojumbo.models.account import AddressType, CustomerAddress, DietaryPreferences, NewsletterPreferences, PushNotificationPreferences

from . import load_fixtures

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from aresponses import ResponsesMockServer
    from syrupy.assertion import SnapshotAssertion

    from aiojumbo.models.auth import Tokens

HOST = "www.jumbo.com"
PATH = "/api/graphql"
CUSTOMER_ID = "12345"
ADDRESS = CustomerAddress(street="Voorbeeldstraat", postal_code="1234AB", house_number=12, city="Voorbeeldstad")
BILLING_ADDRESS = CustomerAddress(
    street="Testlaan", postal_code="4321BA", house_number=3, city="Testdorp", addition="A", type_code=AddressType.BILLING
)
NEWSLETTER = NewsletterPreferences(inspiration=True, ecom=False, extras=True)


def _json(text: str) -> Response:
    return Response(status=200, content_type="application/json", text=text)


def _capture(requests: list[dict[str, Any]], fixture: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(load_fixtures(fixture))

    return handler


@pytest.fixture(name="account_client")
async def account_client_fixture(tokens: Tokens) -> AsyncGenerator[AccountMixin]:
    """Return a logged-in client with the account methods."""
    async with ClientSession() as session, AccountMixin(tokens, session=session) as client:
        yield client


@pytest.mark.parametrize(
    ("method", "args", "kwargs", "operation", "expected_input"),
    [
        pytest.param("update_name", ("Test",), {}, "customerUpdate", {"customer": {"name": {"firstName": "Test"}}}, id="first_name"),
        pytest.param(
            "update_name",
            ("Test", "Tester"),
            {"middle_name": "de"},
            "customerUpdate",
            {"customer": {"name": {"firstName": "Test", "lastName": "Tester", "middleName": "de"}}},
            id="full_name",
        ),
        pytest.param("update_phone_number", ("0612345678",), {}, "customerUpdate", {"customer": {"phoneNumber": "0612345678"}}, id="phone_number"),
        pytest.param(
            "update_delivery_note",
            ("Bel aan bij de buren",),
            {},
            "customerUpdate",
            {"preferences": {"communication": {"deliveryNote": "Bel aan bij de buren"}}},
            id="delivery_note",
        ),
        pytest.param(
            "update_addresses",
            ([ADDRESS, BILLING_ADDRESS],),
            {"delivery_note": ""},
            "customerUpdate",
            {
                "preferences": {"communication": {"deliveryNote": ""}},
                "addresses": [
                    {
                        "street": "Voorbeeldstraat",
                        "postalCode": "1234AB",
                        "houseNumber": 12,
                        "city": "Voorbeeldstad",
                        "addition": None,
                        "country": "NL",
                        "typeCode": "DELIVERY",
                    },
                    {
                        "street": "Testlaan",
                        "postalCode": "4321BA",
                        "houseNumber": 3,
                        "city": "Testdorp",
                        "addition": "A",
                        "country": "NL",
                        "typeCode": "BILLING",
                    },
                ],
            },
            id="addresses",
        ),
        pytest.param(
            "update_communication_preferences",
            (NEWSLETTER, PushNotificationPreferences(transactional=True, inspiration=False, ecom=True, extras=False)),
            {},
            "CustomerUpdatePushNotification",
            {
                "preferences": {
                    "newsletter": {"inspiration": True, "ecom": False, "extras": True},
                    "pushNotifications": {"transactional": True, "inspiration": False, "ecom": True, "extras": False, "sms": False},
                }
            },
            id="communication_transactional_push",
        ),
        pytest.param(
            "update_communication_preferences",
            (NEWSLETTER, PushNotificationPreferences(transactional=False, inspiration=False, ecom=True, extras=False)),
            {},
            "CustomerUpdatePushNotification",
            {
                "preferences": {
                    "newsletter": {"inspiration": True, "ecom": False, "extras": True},
                    "pushNotifications": {"transactional": False, "inspiration": False, "ecom": True, "extras": False},
                }
            },
            id="communication_no_transactional_push",
        ),
        pytest.param(
            "update_sms_notifications",
            (),
            {"enabled": True},
            "CustomerUpdatePushNotification",
            {"preferences": {"pushNotifications": {"sms": True, "transactional": False}}},
            id="sms_on",
        ),
        pytest.param(
            "update_sms_notifications",
            (),
            {"enabled": False},
            "CustomerUpdatePushNotification",
            {"preferences": {"pushNotifications": {"sms": False}}},
            id="sms_off",
        ),
    ],
)
async def test_customer_update(
    aresponses: ResponsesMockServer,
    account_client: AccountMixin,
    method: str,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    operation: str,
    expected_input: dict[str, Any],
) -> None:
    """Test the changes made with customerUpdate."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "account_customer_update.json"))
    assert await getattr(account_client, method)(*args, **kwargs) is None

    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["variables"] == {"input": {"id": CUSTOMER_ID, **expected_input}}
    assert requests[0]["headers"]["Authorization"] == "Bearer access"
    assert requests[0]["headers"]["x-source"] == "JUMBO_MOBILE-account"


async def test_customer_update_rejected(aresponses: ResponsesMockServer, account_client: AccountMixin) -> None:
    """Test Jumbo rejecting a change of the customer."""
    result = {"code": "INVALID_INPUT", "success": False, "error": {"errorMessage": "Invalid phone number"}}
    aresponses.add(HOST, PATH, "POST", _json(json.dumps({"data": {"customerUpdate": result}})))
    with pytest.raises(JumboResponseError, match="Jumbo rejected customerUpdate: INVALID_INPUT: Invalid phone number"):
        await account_client.update_phone_number("1")


async def test_set_favorite_store(aresponses: ResponsesMockServer, account_client: AccountMixin, snapshot: SnapshotAssertion) -> None:
    """Test setting the favourite store."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "account_store.json"))
    aresponses.add(HOST, PATH, "POST", _capture(requests, "account_update_favorite_store.json"))
    store = await account_client.set_favorite_store("3605")

    assert store == snapshot
    assert [request["body"]["operationName"] for request in requests] == ["getComplexNumber", "updateCustomerFavoriteStoreMutation"]
    assert requests[0]["body"]["variables"] == {"storeId": "3605"}
    assert requests[1]["body"]["variables"] == {
        "customerId": CUSTOMER_ID,
        "customer": {
            "preference": {
                "store": {
                    "acquiringStore": {"sapId": "3605", "complexNumber": "33010"},
                    "homeStore": {"city": "Voorbeeldstad", "name": "Jumbo Voorbeeldstad Dorpsstraat", "complexNumber": "33010"},
                }
            }
        },
    }


@pytest.mark.parametrize(
    ("responses", "message"),
    [
        pytest.param(['{"data": {"storeV2": null}}'], "Jumbo does not know store 3605", id="unknown_store"),
        pytest.param(
            [load_fixtures("account_store.json"), '{"data": {"updateCustomer": {"status": "FAILED", "customer": null}}}'],
            "Jumbo rejected updateCustomerFavoriteStoreMutation: FAILED",
            id="rejected",
        ),
    ],
)
async def test_set_favorite_store_errors(aresponses: ResponsesMockServer, account_client: AccountMixin, responses: list[str], message: str) -> None:
    """Test the favourite store is not set."""
    for response in responses:
        aresponses.add(HOST, PATH, "POST", _json(response))
    with pytest.raises(JumboResponseError, match=message):
        await account_client.set_favorite_store("3605")

    aresponses.assert_plan_strictly_followed()


async def test_update_email(aresponses: ResponsesMockServer, account_client: AccountMixin) -> None:
    """Test changing the email address."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "account_update_email.json"))
    await account_client.update_email("old@example.com", "new@example.com", "secret")

    assert requests[0]["body"]["operationName"] == "updateCustomerEmail"
    assert requests[0]["body"]["variables"] == {
        "customerId": CUSTOMER_ID,
        "currentEmail": "old@example.com",
        "newEmail": "new@example.com",
        "password": "secret",
    }


@pytest.mark.parametrize(
    ("response", "message"),
    [
        pytest.param('{"data": {"updateUsername": {"status": "FAILED"}}}', "Jumbo rejected updateCustomerEmail: FAILED", id="status"),
        pytest.param(
            '{"errors": [{"message": "Not allowed", "extensions": {"errorCode": "USER_NOT_AUTHORIZED"}}], "data": null}',
            "USER_NOT_AUTHORIZED",
            id="wrong_password",
        ),
    ],
)
async def test_update_email_rejected(aresponses: ResponsesMockServer, account_client: AccountMixin, response: str, message: str) -> None:
    """Test Jumbo rejecting a new email address, without the password ending up in the error."""
    aresponses.add(HOST, PATH, "POST", _json(response))
    with pytest.raises(JumboResponseError, match=message) as err:
        await account_client.update_email("old@example.com", "new@example.com", "secret")

    assert "secret" not in str(err.value)


async def test_get_dietary_preferences(aresponses: ResponsesMockServer, account_client: AccountMixin, snapshot: SnapshotAssertion) -> None:
    """Test getting the dietary preferences."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "account_dietary_preferences.json"))
    preferences = await account_client.get_dietary_preferences()

    assert preferences == snapshot
    assert requests[0]["body"]["operationName"] == "fetchDietaryPreference"
    assert requests[0]["body"]["variables"] == {"customerId": CUSTOMER_ID}


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        pytest.param('{"data": {"cdmCustomer": {"preference": null}}}', DietaryPreferences(), id="no_preference"),
        pytest.param('{"data": {"cdmCustomer": {"preference": {"dietary": null}}}}', DietaryPreferences(), id="no_dietary"),
    ],
)
async def test_get_dietary_preferences_not_set(
    aresponses: ResponsesMockServer, account_client: AccountMixin, response: str, expected: DietaryPreferences
) -> None:
    """Test a customer without dietary preferences."""
    aresponses.add(HOST, PATH, "POST", _json(response))
    assert await account_client.get_dietary_preferences() == expected


async def test_get_dietary_preferences_no_customer(aresponses: ResponsesMockServer, account_client: AccountMixin) -> None:
    """Test Jumbo returning no customer."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"cdmCustomer": null}}'))
    with pytest.raises(JumboResponseError, match="Jumbo returned no customer"):
        await account_client.get_dietary_preferences()


async def test_update_dietary_preferences(aresponses: ResponsesMockServer, account_client: AccountMixin) -> None:
    """Test changing the dietary preferences sends only the flags that are set."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "account_update_dietary_preferences.json"))
    await account_client.update_dietary_preferences(DietaryPreferences(active=True, no_gluten=True, no_peanut=False))

    assert requests[0]["body"]["operationName"] == "updateDietaryPreferences"
    assert requests[0]["body"]["variables"] == {"customerId": CUSTOMER_ID, "active": True, "noGluten": True, "noPeanut": False}


async def test_search_address(aresponses: ResponsesMockServer, snapshot: SnapshotAssertion) -> None:
    """Test searching an address, which needs no login."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "account_address_search.json"))
    async with AccountMixin() as client:
        addresses = await client.search_address("5462CE", 15)

    assert addresses == snapshot
    assert requests[0]["body"]["operationName"] == "AddressSearch"
    assert requests[0]["body"]["variables"] == {"input": {"postalCode": "5462CE", "houseNumber": 15}}
    assert "Authorization" not in requests[0]["headers"]


async def test_search_address_no_result(aresponses: ResponsesMockServer) -> None:
    """Test an address that Jumbo does not know."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"addressSearch": {"addresses": []}}}'))
    async with AccountMixin() as client:
        assert await client.search_address("9999ZZ", 1) == []


@pytest.mark.parametrize(
    ("method", "args"),
    [
        pytest.param("update_phone_number", ("0612345678",), id="customer_update"),
        pytest.param("set_favorite_store", ("3605",), id="favorite_store"),
        pytest.param("update_email", ("old@example.com", "new@example.com", "secret"), id="email"),
        pytest.param("get_dietary_preferences", (), id="get_dietary"),
        pytest.param("update_dietary_preferences", (DietaryPreferences(active=False),), id="update_dietary"),
    ],
)
async def test_not_logged_in(method: str, args: tuple[Any, ...]) -> None:
    """Test the account needs a login."""
    async with AccountMixin() as client:
        with pytest.raises(JumboAuthenticationError, match="Not logged in"):
            await getattr(client, method)(*args)
