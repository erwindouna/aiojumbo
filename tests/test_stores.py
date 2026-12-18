"""Tests for the stores."""

from datetime import date, datetime
from typing import Any

import pytest
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from syrupy.assertion import SnapshotAssertion

from aiojumbo import JumboResponseError, OpeningHours, StoreDetail, StoreLocationType
from aiojumbo.endpoints.stores import StoresMixin
from aiojumbo.models.stores import STORE_TIME_ZONE

from . import load_fixtures

HOST = "www.jumbo.com"
PATH = "/api/graphql"
STORE_ID = "4735"
STORE = load_fixtures("stores_store.json")
STORE_LIST = load_fixtures("stores_search.json")


def _json(text: str) -> Response:
    return Response(status=200, content_type="application/json", text=text)


def _capture(requests: list[dict[str, Any]], text: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(text)

    return handler


def _local(day: date, hour: int) -> datetime:
    return datetime(day.year, day.month, day.day, hour, tzinfo=STORE_TIME_ZONE)


async def _store() -> StoreDetail:
    async with StoresMixin() as client:
        store = await client.get_store(STORE_ID)
    assert store is not None
    return store


@pytest.mark.parametrize(
    ("method", "kwargs", "response", "operation", "variables"),
    [
        pytest.param("get_store", {"store_id": STORE_ID}, STORE, "GetStoreById", {"storeId": STORE_ID}, id="store"),
        pytest.param(
            "get_store_by_slug",
            {"slug": "https://www.jumbo.com/winkel/utrecht/jumbo-utrecht-rijnkade/"},
            STORE.replace('"storeV2"', '"storeBySlug"'),
            "GetStoreBySlug",
            {"slug": "utrecht/jumbo-utrecht-rijnkade"},
            id="slug",
        ),
        pytest.param(
            "search_stores",
            {"latitude": 52.0907, "longitude": 5.1214},
            STORE_LIST,
            "GetStoreList",
            {"input": {"latitude": "52.0907", "longitude": "5.1214", "page": 0, "locationTypes": ["SUPERMARKET"]}},
            id="search",
        ),
        pytest.param(
            "search_stores",
            {
                "latitude": "52.0907",
                "longitude": "5.1214",
                "distance": 5,
                "page": 1,
                "size": 3,
                "location_types": [StoreLocationType.PICK_UP_POINT, StoreLocationType.SUPERMARKET_PICK_UP_POINT],
            },
            STORE_LIST,
            "GetStoreList",
            {
                "input": {
                    "latitude": "52.0907",
                    "longitude": "5.1214",
                    "page": 1,
                    "locationTypes": ["PICK_UP_POINT", "SUPERMARKET_PICK_UP_POINT"],
                    "distance": 5,
                    "size": 3,
                }
            },
            id="search_page",
        ),
    ],
)
async def test_stores(
    aresponses: ResponsesMockServer,
    snapshot: SnapshotAssertion,
    method: str,
    kwargs: dict[str, Any],
    response: str,
    operation: str,
    variables: dict[str, Any],
) -> None:
    """Test the stores work without a login."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, response))
    async with StoresMixin() as client:
        result = await getattr(client, method)(**kwargs)

    assert result == snapshot
    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["variables"] == variables
    assert requests[0]["headers"]["x-source"] == "JUMBO_MOBILE-store"
    assert "Authorization" not in requests[0]["headers"]


async def test_search_stores_leaves_out_inactive(aresponses: ResponsesMockServer) -> None:
    """Test old copies of a store that offer no way of shopping are left out, like the app does."""
    aresponses.add(HOST, PATH, "POST", _json(STORE_LIST))
    async with StoresMixin() as client:
        result = await client.search_stores(52.0907, 5.1214)

    assert [store.store_id for store in result.stores] == [STORE_ID]
    assert result.stores[0].distance == 0.43
    assert result.total_count == 26


@pytest.mark.parametrize(
    ("method", "response"),
    [
        pytest.param("get_store", '{"data": {"storeV2": null}}', id="store"),
        pytest.param("get_store_by_slug", '{"data": {"storeBySlug": null}}', id="slug_null"),
        pytest.param(
            "get_store_by_slug",
            '{"errors": [{"message": "Failed to fetch from Subgraph \'store-service\'.", "extensions": {"errors": [{"message": "Not Found"}]}}],'
            ' "data": {"storeBySlug": null}}',
            id="slug_not_found",
        ),
    ],
)
async def test_store_unknown(aresponses: ResponsesMockServer, method: str, response: str) -> None:
    """Test a store Jumbo does not know."""
    aresponses.add(HOST, PATH, "POST", _json(response))
    async with StoresMixin() as client:
        assert await getattr(client, method)("nergens/jumbo-nergens") is None


async def test_store_by_slug_error(aresponses: ResponsesMockServer) -> None:
    """Test other errors are not taken for an unknown store."""
    aresponses.add(
        HOST,
        PATH,
        "POST",
        _json('{"errors": [{"message": "Failed", "extensions": {"errors": [{"message": "Internal Server Error"}]}}], "data": null}'),
    )
    async with StoresMixin() as client:
        with pytest.raises(JumboResponseError):
            await client.get_store_by_slug("utrecht/jumbo-utrecht-rijnkade")


@pytest.mark.parametrize(
    ("day", "opens", "closes", "reason"),
    [
        pytest.param(date(2026, 12, 18), 8, 21, None, id="regular"),
        pytest.param(date(2026, 12, 21), 8, 21, None, id="regular_monday"),
        pytest.param(date(2026, 12, 20), 10, 21, "Aanloop feestdagen", id="extra_sunday"),
        pytest.param(date(2026, 12, 24), 8, 19, "Kerstavond", id="early_closing"),
        pytest.param(date(2026, 12, 25), None, None, "1e Kerstdag", id="closed"),
        pytest.param(date(2027, 1, 1), None, None, "Nieuwjaarsdag", id="closed_new_year"),
    ],
)
async def test_opening_hours(aresponses: ResponsesMockServer, day: date, opens: int | None, closes: int | None, reason: str | None) -> None:
    """Test the opening hours of a day are local times, with the exceptions of the app."""
    aresponses.add(HOST, PATH, "POST", _json(STORE))
    store_day = (await _store()).for_date(day)

    assert store_day.day == day
    assert store_day.opens_at == (_local(day, opens) if opens is not None else None)
    assert store_day.closes_at == (_local(day, closes) if closes is not None else None)
    assert store_day.closed is (opens is None)
    assert store_day.special is (reason is not None)
    assert store_day.reason == reason


@pytest.mark.parametrize(
    ("hour", "is_open"),
    [
        pytest.param(7, False, id="before"),
        pytest.param(8, True, id="opening"),
        pytest.param(20, True, id="evening"),
        pytest.param(21, False, id="closing"),
    ],
)
async def test_is_open_at(aresponses: ResponsesMockServer, hour: int, is_open: bool) -> None:
    """Test whether the store is open at a moment."""
    aresponses.add(HOST, PATH, "POST", _json(STORE))
    day = date(2026, 12, 18)

    assert (await _store()).for_date(day).is_open_at(_local(day, hour)) is is_open


def test_closed_day_is_never_open() -> None:
    """Test a closed day."""
    store_day = OpeningHours().for_date(date(2026, 12, 18))

    assert store_day.closed
    assert not store_day.is_open_at(_local(date(2026, 12, 18), 12))


def test_store_without_opening_hours() -> None:
    """Test a store for which Jumbo has no opening hours."""
    assert StoreDetail(store_id=STORE_ID).for_date(date(2026, 12, 18)).closed


def test_exception_without_end() -> None:
    """Test an exception without an end closes at the regular time."""
    hours = OpeningHours.from_dict(
        {"friday": {"opensAt": "07:00:00.000Z", "closesAt": "20:00:00.000Z"}, "exceptions": [{"startsOn": "2026-12-18T09:00:00Z", "endsOn": None}]}
    )
    store_day = hours.for_date(date(2026, 12, 18))

    assert store_day.opens_at == _local(date(2026, 12, 18), 10)
    assert store_day.closes_at == _local(date(2026, 12, 18), 21)
    assert store_day.special
