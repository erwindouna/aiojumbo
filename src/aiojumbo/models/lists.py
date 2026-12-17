"""Models for Jumbo product lists and the in-store shopping list."""

from dataclasses import dataclass, field
from enum import StrEnum

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.products import Product


class ProductListSort(StrEnum):
    """Order of the products in a product list."""

    CATEGORY = "category"
    LAST_ADDED = "lastAdded"
    LAST_TIME_BOUGHT = "lastTimeBought"
    TIMES_BOUGHT = "timesBought"


@dataclass(kw_only=True)
class ProductListAuthor(DataClassORJSONMixin):
    """Author of a product list."""

    name: str | None = None


@dataclass(kw_only=True)
class ProductListQuantity(DataClassORJSONMixin):
    """Quantity of a product on a product list."""

    amount: float
    unit: str | None = None


@dataclass(kw_only=True)
class ProductListItem(DataClassORJSONMixin):
    """A product on a product list."""

    id: str | None = None
    sku: str | None = None
    order_index: int | None = field(default=None, metadata=field_options(alias="orderIndex"))
    product: Product | None = None
    quantity: ProductListQuantity | None = None


@dataclass(kw_only=True)
class ProductList(DataClassORJSONMixin):
    """A product list."""

    id: str
    type: str | None = None
    title: str | None = None
    description: str | None = None
    user_id: str | None = field(default=None, metadata=field_options(alias="userID"))
    author: ProductListAuthor | None = None
    items: list[ProductListItem] = field(default_factory=list)
    labels: list[str] | None = None
    is_followed_by_me: bool | None = field(default=None, metadata=field_options(alias="isFollowedByMe"))
    followers_count: int | None = field(default=None, metadata=field_options(alias="followersCount"))
    is_public: bool | None = field(default=None, metadata=field_options(alias="isPublic"))
    has_reached_product_limit: bool | None = field(default=None, metadata=field_options(alias="hasReachedProductLimit"))
    products_count: int | None = field(default=None, metadata=field_options(alias="productsCount"))
    sort_options: list[str] | None = field(default=None, metadata=field_options(alias="sortOptions"))


@dataclass(kw_only=True)
class ProductListPage(DataClassORJSONMixin):
    """Product lists of one kind."""

    total: int | None = None
    items: list[ProductList] = field(default_factory=list)


@dataclass(kw_only=True)
class FollowingProductLists(DataClassORJSONMixin):
    """Product lists of others that the customer follows."""

    total: int | None = None


@dataclass(kw_only=True)
class CustomerProductLists(DataClassORJSONMixin):
    """The product lists of a customer; each list carries at most a few items, as thumbnails."""

    customer_lists: ProductListPage = field(metadata=field_options(alias="customerLists"))
    favourite_lists: ProductListPage = field(metadata=field_options(alias="favouriteLists"))
    following_lists: FollowingProductLists | None = field(default=None, metadata=field_options(alias="followingLists"))

    @property
    def favourites(self) -> ProductList | None:
        """Return the list of favourite products, if the customer has one."""
        return next(iter(self.favourite_lists.items), None)


@dataclass(kw_only=True)
class EarlierBoughtProducts(DataClassORJSONMixin):
    """Products the customer bought before."""

    products_count: int | None = None
    sort_options: list[str] | None = None
    products: list[Product] = field(default_factory=list)


@dataclass(kw_only=True)
class ShoppingListItem(DataClassORJSONMixin):
    """An item on the in-store shopping list: free text (`term`) or a product (`sku`)."""

    id: str
    completed: bool
    term: str | None = None
    sku: str | None = None


@dataclass(kw_only=True)
class ShoppingList(DataClassORJSONMixin):
    """The in-store shopping list."""

    is_active: bool | None = field(default=None, metadata=field_options(alias="isActive"))
    items: list[ShoppingListItem] = field(default_factory=list)
