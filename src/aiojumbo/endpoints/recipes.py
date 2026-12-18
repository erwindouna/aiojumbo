"""Recipes of the Jumbo API."""

from typing import Any

from aiojumbo.client import JumboClient
from aiojumbo.models.recipes import Recipe, RecipeSearch
from aiojumbo.queries import recipes as queries


class RecipesMixin(JumboClient):
    """Search recipes and look up their ingredients."""

    async def search_recipes(self, terms: str, *, offset: int = 0, limit: int | None = None) -> RecipeSearch:
        """Search recipes, one page at a time; `count` of the result is the total."""
        search_input: dict[str, Any] = {"searchTerms": terms, "offSet": offset}
        if limit is not None:
            search_input["limit"] = limit
        data = await self._graphql("recipes", "getRecipes", queries.SEARCH_RECIPES, {"input": search_input}, authenticated=False)
        return RecipeSearch.from_dict(data["searchRecipes"])

    async def get_recipe(self, recipe_id: str, portions: int | None = None) -> Recipe | None:
        """Return a recipe with its ingredients for a number of portions, or None when it does not exist.

        Without `portions` Jumbo uses the number of persons of the recipe. The ingredient amounts follow the portions.
        """
        variables: dict[str, Any] = {"id": recipe_id}
        if portions is not None:
            variables["portions"] = portions
        data = await self._graphql("recipes", "getRecipe", queries.RECIPE, variables, authenticated=False)
        return Recipe.from_dict(data["recipe"]) if data["recipe"] else None
