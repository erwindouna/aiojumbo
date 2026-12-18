"""Models for Jumbo recipes."""

from dataclasses import dataclass, field

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.basket import NewBasketLine
from aiojumbo.models.products import Product


@dataclass(kw_only=True)
class RecipeAuthor(DataClassORJSONMixin):
    """Author of a recipe."""

    name: str | None = None


@dataclass(kw_only=True)
class RecipeRating(DataClassORJSONMixin):
    """Rating of a recipe by Jumbo customers."""

    count: int | None = None
    value: float | None = None


@dataclass(kw_only=True)
class RecipeSummary(DataClassORJSONMixin):
    """A recipe as a search lists it."""

    id: str
    title: str
    cooking_time: int | None = field(default=None, metadata=field_options(alias="time"))
    image: str | None = field(default=None, metadata=field_options(alias="fullImageUrl"))
    link: str | None = None
    number_of_ingredients: int | None = field(default=None, metadata=field_options(alias="numberOfIngredients"))
    author: RecipeAuthor | None = None
    rating: RecipeRating | None = None
    cooking_tip: str | None = field(default=None, metadata=field_options(alias="cookingTip"))
    course: str | None = None
    dish_type: str | None = field(default=None, metadata=field_options(alias="dishType"))
    calories: int | None = None
    number_of_persons: int | None = field(default=None, metadata=field_options(alias="numberOfPersons"))


@dataclass(kw_only=True)
class RecipeSearch(DataClassORJSONMixin):
    """One page of a recipe search."""

    count: int
    start: int | None = None
    recipes: list[RecipeSummary] = field(default_factory=list, metadata=field_options(alias="items"))


@dataclass(kw_only=True)
class RecipeProductQuantity(DataClassORJSONMixin):
    """How many of a product an ingredient needs."""

    amount: int


@dataclass(kw_only=True)
class RecipeIngredient(DataClassORJSONMixin):
    """An ingredient of a recipe, with the product Jumbo links to it."""

    name: str
    amount: str | None = field(default=None, metadata=field_options(alias="quantity"))
    product_quantity: RecipeProductQuantity | None = field(default=None, metadata=field_options(alias="quantityOfProductRequired"))
    product: Product | None = None


@dataclass(kw_only=True)
class RecipeKitchenUtensil(DataClassORJSONMixin):
    """A kitchen utensil a recipe needs."""

    name: str


@dataclass(kw_only=True)
class RecipeNutrition(DataClassORJSONMixin):
    """Nutritional value of one portion of a recipe."""

    name: str
    quantity: float | None = None
    unit: str | None = None


@dataclass(kw_only=True)
class RecipeLabel(DataClassORJSONMixin):
    """A label of a recipe, linking to similar recipes."""

    label: str
    relative_url: str | None = field(default=None, metadata=field_options(alias="relativeUrl"))


@dataclass(kw_only=True)
class Recipe(RecipeSummary):
    """A recipe with its ingredients and instructions."""

    description: str | None = None
    instructions: list[str] = field(default_factory=list)
    kitchen_utensils: list[RecipeKitchenUtensil] = field(default_factory=list, metadata=field_options(alias="kitchenUtensils"))
    nutritions: list[RecipeNutrition] = field(default_factory=list)
    labels: list[RecipeLabel] = field(default_factory=list)
    ingredients: list[RecipeIngredient] = field(default_factory=list)

    def basket_lines(self) -> list[NewBasketLine]:
        """Return the products of the ingredients as lines for `add_basket_lines`, the way the app adds a recipe to the basket.

        Ingredients without a product, such as water or a kitchen utensil, and products that cannot be ordered are left out.
        """
        return [
            NewBasketLine(sku=ingredient.product.sku, quantity=ingredient.product_quantity.amount if ingredient.product_quantity else 1)
            for ingredient in self.ingredients
            if ingredient.product is not None and ingredient.product.orderable
        ]
