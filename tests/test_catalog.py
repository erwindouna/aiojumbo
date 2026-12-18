"""Tests for the product catalog."""

import json
from typing import Any

import pytest
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from syrupy.assertion import SnapshotAssertion

from aiojumbo.endpoints.catalog import CatalogMixin
from aiojumbo.models.catalog import ProductSort, SearchType

from . import load_fixtures

HOST = "www.jumbo.com"
PATH = "/api/graphql"
SKU = "305425PAK"


def _json(text: str) -> Response:
    return Response(status=200, content_type="application/json", text=text)


def _capture(requests: list[dict[str, Any]], fixture: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(load_fixtures(fixture))

    return handler


@pytest.mark.parametrize(
    ("method", "kwargs", "fixture", "domain", "operation", "variables"),
    [
        pytest.param(
            "get_products", {"skus": [SKU, "000000XXX"]}, "catalog_products.json", "product", "Products", {"skus": [SKU, "000000XXX"]}, id="products"
        ),
        pytest.param("get_product", {"sku": SKU}, "catalog_product_detail.json", "product", "productDetail", {"sku": SKU}, id="product"),
        pytest.param(
            "get_product_alternatives",
            {"sku": "498518PAK"},
            "catalog_product_alternatives.json",
            "product",
            "GetProductAlternatives",
            {"sku": "498518PAK"},
            id="alternatives",
        ),
        pytest.param(
            "get_search_suggestions",
            {"terms": "melk"},
            "catalog_search_suggestions.json",
            "search",
            "SearchSuggestions",
            {"input": {"searchTerms": "melk", "bloomreachCookieId": "", "currentUrl": "", "previousUrl": ""}},
            id="suggestions",
        ),
        pytest.param(
            "search",
            {"terms": "melk"},
            "catalog_search.json",
            "search",
            "SearchProducts",
            {"input": {"searchType": "keyword", "searchTerms": "melk", "offSet": 0}},
            id="search",
        ),
        pytest.param(
            "search",
            {
                "terms": "producten",
                "search_type": SearchType.CATEGORY,
                "offset": 24,
                "limit": 25,
                "sort": ProductSort.PRICE_ASC,
                "friendly_url": "zuivel-eieren-boter/melk",
            },
            "catalog_search.json",
            "search",
            "SearchProducts",
            {
                "input": {
                    "searchType": "category",
                    "searchTerms": "producten",
                    "offSet": 24,
                    "limit": 25,
                    "sort": "PRICE_ASC",
                    "friendlyUrl": "zuivel-eieren-boter/melk",
                }
            },
            id="search_page",
        ),
    ],
)
async def test_catalog(
    aresponses: ResponsesMockServer,
    snapshot: SnapshotAssertion,
    method: str,
    kwargs: dict[str, Any],
    fixture: str,
    domain: str,
    operation: str,
    variables: dict[str, Any],
) -> None:
    """Test the catalog works without a login."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, fixture))
    async with CatalogMixin() as client:
        result = await getattr(client, method)(**kwargs)

    assert result == snapshot
    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["variables"] == variables
    assert requests[0]["headers"]["x-source"] == f"JUMBO_MOBILE-{domain}"
    assert "Authorization" not in requests[0]["headers"]
    assert "@client" not in requests[0]["body"]["query"]


async def test_get_products_skips_unknown(aresponses: ResponsesMockServer) -> None:
    """Test the placeholder Jumbo returns for an unknown SKU is left out."""
    aresponses.add(HOST, PATH, "POST", _json(load_fixtures("catalog_products.json")))
    async with CatalogMixin() as client:
        products = await client.get_products([SKU, "000000XXX"])

    assert [product.sku for product in products] == [SKU]


async def test_get_product_unknown(aresponses: ResponsesMockServer) -> None:
    """Test a product that does not exist."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"product": null}}'))
    async with CatalogMixin() as client:
        assert await client.get_product("000000XXX") is None


async def test_get_product_alternatives_unknown(aresponses: ResponsesMockServer) -> None:
    """Test an unknown product has no alternatives."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"product": null}}'))
    async with CatalogMixin() as client:
        assert await client.get_product_alternatives("000000XXX") == []


async def test_get_products_promotions(aresponses: ResponsesMockServer, snapshot: SnapshotAssertion) -> None:
    """Test the promotions of products, with their labels as one text."""
    aresponses.add(HOST, PATH, "POST", _json(load_fixtures("catalog_products_promotions.json")))
    async with CatalogMixin() as client:
        products = await client.get_products(["361024PAK", "170387ZK"])

    assert products == snapshot
    assert [product.promotions[0].text for product in products] == ["50% korting", "2 voor 2,99"]


@pytest.mark.parametrize(
    ("barcode", "terms"),
    [
        pytest.param("8711715880154", "8711715880154", id="ean13"),
        pytest.param(" 8711715880154\n", "8711715880154", id="whitespace"),
        pytest.param("08711715880154", "8711715880154", id="gtin14"),
        pytest.param("711715880154", "0711715880154", id="upca"),
        pytest.param("80730477", "80730477", id="ean8"),
    ],
)
async def test_get_product_by_barcode(aresponses: ResponsesMockServer, barcode: str, terms: str) -> None:
    """Test a barcode is searched as keyword, the way the scanner of the app does."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, "catalog_search_barcode.json"))
    async with CatalogMixin() as client:
        product = await client.get_product_by_barcode(barcode)

    assert product is not None
    assert product.sku == SKU
    assert product.ean == "8711715880154"
    assert requests[0]["body"]["variables"] == {"input": {"searchType": "keyword", "searchTerms": terms, "offSet": 0}}


@pytest.mark.parametrize(
    ("products", "sku"),
    [
        pytest.param([], None, id="unknown"),
        pytest.param(
            [{"sku": "1PAK", "title": "Eerste", "ean": "1"}, {"sku": "2PAK", "title": "Tweede", "ean": "8711715880154"}], "2PAK", id="match"
        ),
        pytest.param([{"sku": "1PAK", "title": "Eerste", "ean": None}], "1PAK", id="first"),
    ],
)
async def test_get_product_by_barcode_results(aresponses: ResponsesMockServer, products: list[dict[str, Any]], sku: str | None) -> None:
    """Test the product with the barcode is preferred over the first search result."""
    aresponses.add(HOST, PATH, "POST", _json(json.dumps({"data": {"searchProducts": {"count": len(products), "products": products}}})))
    async with CatalogMixin() as client:
        product = await client.get_product_by_barcode("8711715880154")

    assert (product.sku if product else None) == sku


async def test_get_product_by_barcode_invalid() -> None:
    """Test text that is not a barcode is refused before calling Jumbo."""
    async with CatalogMixin() as client:
        with pytest.raises(ValueError, match="Not a barcode"):
            await client.get_product_by_barcode("melk")
