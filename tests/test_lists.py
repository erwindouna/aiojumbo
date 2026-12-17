"""Tests for the product lists and the in-store shopping list."""

import json
from typing import TYPE_CHECKING, Any

import pytest
from aiohttp import ClientSession
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from freezegun import freeze_time
from syrupy.assertion import SnapshotAssertion

from aiojumbo import JumboResponseError, Tokens
from aiojumbo.endpoints.lists import ListsMixin
from aiojumbo.models.lists import ProductListSort

from . import load_fixtures

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

HOST = "www.jumbo.com"
PATH = "/api/graphql"
SKU = "305425PAK"
REFERENCE_DATE = "2026-12-17T09:52:00.000Z"


def _json(text: str) -> Response:
    return Response(status=200, content_type="application/json", text=text)


def _capture(requests: list[dict[str, Any]], fixture: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(load_fixtures(fixture))

    return handler


@pytest.fixture(name="lists_client")
async def lists_client_fixture(tokens: Tokens) -> AsyncGenerator[ListsMixin]:
    """Return a logged-in client with the lists endpoints."""
    async with ClientSession() as session, ListsMixin(tokens, session=session) as client:
        yield client


@pytest.mark.parametrize(
    ("method", "kwargs", "fixture", "operation", "variables"),
    [
        pytest.param(
            "get_product_lists",
            {},
            "lists_customer_product_lists.json",
            "GetCustomerProductLists",
            {"listPagination": {"offset": 0, "limit": 25}, "listItemPagination": {"offset": 0, "limit": 4}},
            id="get_product_lists",
        ),
        pytest.param(
            "get_product_list",
            {"list_id": "list-1"},
            "lists_product_list.json",
            "GetProductList",
            {"listId": "list-1", "listItemsPagination": {"offset": 0, "limit": 25}, "referenceDate": REFERENCE_DATE},
            id="get_product_list",
        ),
        pytest.param(
            "get_product_list",
            {"list_id": "list-1", "sort": ProductListSort.LAST_ADDED, "offset": 25},
            "lists_product_list.json",
            "GetProductList",
            {"listId": "list-1", "sort": "lastAdded", "listItemsPagination": {"offset": 25, "limit": 25}, "referenceDate": REFERENCE_DATE},
            id="get_product_list_sorted_next_page",
        ),
        pytest.param(
            "get_earlier_bought_products",
            {},
            "lists_earlier_bought.json",
            "productListV2Query",
            {"productListV2Id": "mostorearlierbought", "sort": "timesBought", "pagination": {"limit": 24, "offset": 0}},
            id="get_earlier_bought_products",
        ),
        pytest.param(
            "get_product_list_skus",
            {"list_id": "list-1"},
            "lists_product_list_skus.json",
            "GetProductListSkus",
            {"productListV2Id": "list-1"},
            id="get_product_list_skus",
        ),
        pytest.param(
            "get_earlier_bought_skus",
            {},
            "lists_product_list_skus.json",
            "GetProductListSkus",
            {"productListV2Id": "mostorearlierbought"},
            id="get_earlier_bought_skus",
        ),
        pytest.param(
            "search_earlier_bought_products",
            {"terms": "melk", "skus": [SKU, "498518PAK"]},
            "lists_search_earlier_bought.json",
            "GetEarlierBoughtListSearchResult",
            {"input": {"offSet": 0, "searchType": "keyword", "searchTerms": "melk", "skuFilter": f"{SKU},498518PAK"}},
            id="search_earlier_bought_products",
        ),
        pytest.param(
            "search_earlier_bought_products",
            {"terms": "melk", "skus": [SKU], "offset": 10, "limit": 10},
            "lists_search_earlier_bought.json",
            "GetEarlierBoughtListSearchResult",
            {"input": {"offSet": 10, "searchType": "keyword", "searchTerms": "melk", "skuFilter": SKU, "limit": 10}},
            id="search_earlier_bought_products_next_page",
        ),
        pytest.param(
            "create_product_list",
            {"title": "Weekboodschappen"},
            "lists_create_product_list.json",
            "CreateProductList",
            {"input": {"title": "Weekboodschappen"}},
            id="create_product_list",
        ),
        pytest.param(
            "delete_product_list",
            {"list_id": "list-1"},
            "lists_delete_product_list.json",
            "DeleteProductList",
            {"listId": "list-1"},
            id="delete_product_list",
        ),
        pytest.param(
            "add_product_list_item",
            {"list_id": "list-1", "sku": SKU, "quantity": 2},
            "lists_add_product_list_item.json",
            "AddProductListItem",
            {"listId": "list-1", "referenceDate": REFERENCE_DATE, "input": {"product": {"id": SKU}, "quantity": {"amount": 2, "unit": "pieces"}}},
            id="add_product_list_item",
        ),
        pytest.param(
            "remove_product_list_item",
            {"list_id": "list-1", "sku": SKU},
            "lists_delete_product_list_item.json",
            "DeleteProductListItemBySku",
            {"listId": "list-1", "sku": SKU},
            id="remove_product_list_item",
        ),
        pytest.param("get_shopping_list", {}, "lists_shopping_list.json", "ShoppingList", {}, id="get_shopping_list"),
        pytest.param(
            "add_shopping_list_item",
            {"term": "bakpapier"},
            "lists_edit_shopping_list_items.json",
            "EditShoppingListItems",
            {"input": {"items": [{"term": "bakpapier", "completed": False}]}},
            id="add_shopping_list_term",
        ),
        pytest.param(
            "add_shopping_list_item",
            {"sku": SKU},
            "lists_edit_shopping_list_items.json",
            "EditShoppingListItems",
            {"input": {"items": [{"sku": SKU, "completed": False}]}},
            id="add_shopping_list_sku",
        ),
        pytest.param(
            "update_shopping_list_item",
            {"item_id": "sl-1", "completed": True, "term": "bakpapier"},
            "lists_edit_shopping_list_items.json",
            "EditShoppingListItems",
            {"input": {"items": [{"id": "sl-1", "term": "bakpapier", "sku": None, "completed": True}]}},
            id="update_shopping_list_item",
        ),
        pytest.param(
            "remove_shopping_list_items",
            {"item_ids": ["sl-1", "sl-2"]},
            "lists_remove_shopping_list_items.json",
            "RemoveShoppingListItems",
            {"input": {"shoppingListItemIds": ["sl-1", "sl-2"]}},
            id="remove_shopping_list_items",
        ),
        pytest.param(
            "toggle_shopping_list",
            {"active": True},
            "lists_toggle_shopping_list.json",
            "toggleShoppingList",
            {"input": {"active": True}},
            id="toggle_shopping_list",
        ),
    ],
)
async def test_lists(
    aresponses: ResponsesMockServer,
    lists_client: ListsMixin,
    snapshot: SnapshotAssertion,
    method: str,
    kwargs: dict[str, Any],
    fixture: str,
    operation: str,
    variables: dict[str, Any],
) -> None:
    """Test the requests and results of the lists endpoints."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, fixture))
    with freeze_time("2026-12-17T09:52:31.123456+00:00"):
        result = await getattr(lists_client, method)(**kwargs)

    assert result == snapshot
    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["variables"] == variables
    assert requests[0]["headers"]["Authorization"] == "Bearer access"
    assert requests[0]["headers"]["x-source"] == "JUMBO_MOBILE-list"


async def test_search_earlier_bought_products_fetches_skus(aresponses: ResponsesMockServer, lists_client: ListsMixin) -> None:
    """Test searching the earlier bought products looks up their SKUs first when they are not passed."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "lists_product_list_skus.json"))
    aresponses.add(HOST, PATH, "POST", _capture(requests, "lists_search_earlier_bought.json"))
    result = await lists_client.search_earlier_bought_products("melk")

    assert [product.sku for product in result.products] == [SKU]
    assert [request["body"]["operationName"] for request in requests] == ["GetProductListSkus", "GetEarlierBoughtListSearchResult"]
    assert requests[1]["body"]["variables"]["input"]["skuFilter"] == f"{SKU},498518PAK"


@pytest.mark.parametrize("skus_response", [pytest.param({"skus": []}, id="empty"), pytest.param({"skus": None}, id="null")])
async def test_search_earlier_bought_products_nothing_bought(
    aresponses: ResponsesMockServer, lists_client: ListsMixin, skus_response: dict[str, Any]
) -> None:
    """Test searching without earlier bought products does not search all products."""
    aresponses.add(HOST, PATH, "POST", _json(json.dumps({"data": {"productListV2": skus_response}})))
    result = await lists_client.search_earlier_bought_products("melk")

    assert result.count == 0
    assert result.products == []
    aresponses.assert_plan_strictly_followed()


async def test_favourites(aresponses: ResponsesMockServer, lists_client: ListsMixin) -> None:
    """Test the favourites list is found among the product lists."""
    aresponses.add(HOST, PATH, "POST", _json(load_fixtures("lists_customer_product_lists.json")))
    lists = await lists_client.get_product_lists()

    assert lists.favourites is not None
    assert lists.favourites.id == "list-fav"


@pytest.mark.parametrize(
    ("method", "args"),
    [
        pytest.param("get_product_list", ("list-1",), id="product_list"),
        pytest.param("get_earlier_bought_products", (), id="earlier_bought"),
        pytest.param("get_product_list_skus", ("list-1",), id="product_list_skus"),
    ],
)
async def test_product_list_missing(aresponses: ResponsesMockServer, lists_client: ListsMixin, method: str, args: tuple[str, ...]) -> None:
    """Test a product list that does not exist."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"productListV2": null}}'))
    with pytest.raises(JumboResponseError, match="without a product list"):
        await getattr(lists_client, method)(*args)


@pytest.mark.parametrize(
    ("method", "args", "kwargs", "field"),
    [
        pytest.param("get_shopping_list", (), {}, "shoppingList", id="get"),
        pytest.param("add_shopping_list_item", (), {"term": "bakpapier"}, "editShoppingListItems", id="add"),
        pytest.param("update_shopping_list_item", ("sl-1",), {"completed": True, "sku": SKU}, "editShoppingListItems", id="update"),
        pytest.param("remove_shopping_list_items", (["sl-1"],), {}, "removeShoppingListItems", id="remove"),
        pytest.param("toggle_shopping_list", (), {"active": False}, "toggleShoppingList", id="toggle"),
    ],
)
async def test_shopping_list_error(
    aresponses: ResponsesMockServer, lists_client: ListsMixin, method: str, args: tuple[Any, ...], kwargs: dict[str, Any], field: str
) -> None:
    """Test Jumbo rejecting a shopping list operation."""
    aresponses.add(HOST, PATH, "POST", _json(json.dumps({"data": {field: {"reason": "NOT_FOUND", "errorMessage": "No shopping list"}}})))
    with pytest.raises(JumboResponseError, match="NOT_FOUND: No shopping list"):
        await getattr(lists_client, method)(*args, **kwargs)


@pytest.mark.parametrize(
    ("method", "args", "kwargs", "match"),
    [
        pytest.param("create_product_list", ("x" * 201,), {}, "at most 200", id="title_too_long"),
        pytest.param("add_shopping_list_item", (), {"term": "x" * 91}, "at most 90", id="term_too_long"),
        pytest.param("update_shopping_list_item", ("sl-1",), {"completed": False, "term": "x" * 91}, "at most 90", id="update_term_too_long"),
        pytest.param("add_shopping_list_item", (), {}, "either a term or a sku", id="nothing_to_add"),
        pytest.param("add_shopping_list_item", (), {"term": "melk", "sku": SKU}, "either a term or a sku", id="term_and_sku"),
    ],
)
async def test_invalid_input(
    aresponses: ResponsesMockServer, lists_client: ListsMixin, method: str, args: tuple[Any, ...], kwargs: dict[str, Any], match: str
) -> None:
    """Test input the Jumbo app would not send is refused before a request is made."""
    with pytest.raises(ValueError, match=match):
        await getattr(lists_client, method)(*args, **kwargs)

    aresponses.assert_plan_strictly_followed()
