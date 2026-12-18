"""Tests for recipes."""

from typing import Any

import pytest
from aiohttp.web import Request, Response
from aresponses import ResponsesMockServer
from syrupy.assertion import SnapshotAssertion

from aiojumbo import NewBasketLine, Product, Recipe, RecipeIngredient, RecipeProductQuantity
from aiojumbo.endpoints.recipes import RecipesMixin
from aiojumbo.models.products import AssortmentEligibility

from . import load_fixtures

HOST = "www.jumbo.com"
PATH = "/api/graphql"
RECIPE_ID = "506082"


def _json(text: str) -> Response:
    return Response(status=200, content_type="application/json", text=text)


def _capture(requests: list[dict[str, Any]], fixture: str) -> Any:
    async def handler(request: Request) -> Response:
        requests.append({"headers": dict(request.headers), "body": await request.json()})
        return _json(load_fixtures(fixture))

    return handler


@pytest.mark.parametrize(
    ("method", "kwargs", "fixture", "operation", "variables"),
    [
        pytest.param(
            "search_recipes",
            {"terms": "lasagne"},
            "recipes_search.json",
            "getRecipes",
            {"input": {"searchTerms": "lasagne", "offSet": 0}},
            id="search",
        ),
        pytest.param(
            "search_recipes",
            {"terms": "lasagne", "offset": 2, "limit": 2},
            "recipes_search.json",
            "getRecipes",
            {"input": {"searchTerms": "lasagne", "offSet": 2, "limit": 2}},
            id="search_page",
        ),
        pytest.param("get_recipe", {"recipe_id": RECIPE_ID}, "recipes_recipe.json", "getRecipe", {"id": RECIPE_ID}, id="recipe"),
        pytest.param(
            "get_recipe",
            {"recipe_id": RECIPE_ID, "portions": 2},
            "recipes_recipe.json",
            "getRecipe",
            {"id": RECIPE_ID, "portions": 2},
            id="recipe_portions",
        ),
    ],
)
async def test_recipes(
    aresponses: ResponsesMockServer,
    snapshot: SnapshotAssertion,
    method: str,
    kwargs: dict[str, Any],
    fixture: str,
    operation: str,
    variables: dict[str, Any],
) -> None:
    """Test recipes work without a login."""
    requests: list[dict[str, Any]] = []
    aresponses.add(HOST, PATH, "POST", _capture(requests, fixture))
    async with RecipesMixin() as client:
        result = await getattr(client, method)(**kwargs)

    assert result == snapshot
    assert requests[0]["body"]["operationName"] == operation
    assert requests[0]["body"]["variables"] == variables
    assert requests[0]["headers"]["x-source"] == "JUMBO_MOBILE-recipes"
    assert "Authorization" not in requests[0]["headers"]


async def test_get_recipe_unknown(aresponses: ResponsesMockServer) -> None:
    """Test a recipe that does not exist."""
    aresponses.add(HOST, PATH, "POST", _json('{"data": {"recipe": null}}'))
    async with RecipesMixin() as client:
        assert await client.get_recipe("999999999") is None


async def test_recipe_basket_lines(aresponses: ResponsesMockServer) -> None:
    """Test the ingredients with a product become basket lines, the utensil without a product is left out."""
    aresponses.add(HOST, PATH, "POST", _json(load_fixtures("recipes_recipe.json")))
    async with RecipesMixin() as client:
        recipe = await client.get_recipe(RECIPE_ID, 2)

    assert recipe is not None
    assert recipe.basket_lines() == [
        NewBasketLine(sku=ingredient.product.sku, quantity=1) for ingredient in recipe.ingredients if ingredient.product is not None
    ]
    assert len(recipe.basket_lines()) == len(recipe.ingredients) - 1


def test_recipe_basket_lines_quantity_and_orderable() -> None:
    """Test the product quantity is used and products that cannot be ordered are left out."""
    orderable = AssortmentEligibility(orderable=True)
    recipe = Recipe(
        id="1",
        title="Pannenkoeken",
        ingredients=[
            RecipeIngredient(
                name="melk",
                product_quantity=RecipeProductQuantity(amount=2),
                product=Product(sku="A", title="Melk", assortment_eligibility=orderable),
            ),
            RecipeIngredient(name="eieren", product=Product(sku="B", title="Eieren", assortment_eligibility=orderable)),
            RecipeIngredient(name="bloem", product=Product(sku="C", title="Bloem", assortment_eligibility=AssortmentEligibility(orderable=False))),
            RecipeIngredient(name="water"),
        ],
    )

    assert recipe.basket_lines() == [NewBasketLine(sku="A", quantity=2), NewBasketLine(sku="B", quantity=1)]
