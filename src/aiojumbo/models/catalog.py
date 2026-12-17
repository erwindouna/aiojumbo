"""Models for the Jumbo product catalog."""

from dataclasses import dataclass, field
from enum import StrEnum

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.products import Product


class SearchType(StrEnum):
    """What the search terms of a product search are."""

    KEYWORD = "keyword"
    CATEGORY = "category"


class ProductSort(StrEnum):
    """Order of the products of a search."""

    RANK_A = "RANK_A"
    RANK_B = "RANK_B"
    PRICE_ASC = "PRICE_ASC"
    PRICE_DESC = "PRICE_DESC"
    PRICE_PER_WEIGHT_MEASURE_ASC = "PRICE_PER_WEIGHT_MEASURE_ASC"


@dataclass(kw_only=True)
class ProductCategory(DataClassORJSONMixin):
    """A category a product is in."""

    id: str | None = None
    name: str | None = None
    path: str | None = None


@dataclass(kw_only=True)
class ProductAllergens(DataClassORJSONMixin):
    """Allergens of a product."""

    contains: list[str] | None = None
    may_contain: list[str] | None = field(default=None, metadata=field_options(alias="mayContain"))


@dataclass(kw_only=True)
class NutriScore(DataClassORJSONMixin):
    """Nutri-Score of a product."""

    value: str | None = None


@dataclass(kw_only=True)
class ProductDetail(Product):
    """A product with its descriptive details."""

    ean: str | None = None
    root_category: str | None = field(default=None, metadata=field_options(alias="rootCategory"))
    categories: list[ProductCategory] | None = None
    canonical_url: str | None = field(default=None, metadata=field_options(alias="canonicalUrl"))
    description: str | None = None
    ingredients: list[str] | None = None
    allergens: ProductAllergens | None = field(default=None, metadata=field_options(alias="productAllergens"))
    nutri_score: NutriScore | None = field(default=None, metadata=field_options(alias="nutriScore"))
    storage: str | None = None
    preparation_and_usage: str | None = field(default=None, metadata=field_options(alias="preparationAndUsage"))
    origin: str | None = None
    alcohol_by_volume: str | None = field(default=None, metadata=field_options(alias="alcoholByVolume"))
    regulated_product_name: str | None = field(default=None, metadata=field_options(alias="regulatedProductName"))
    safety_warning: str | None = field(default=None, metadata=field_options(alias="safetyWarning"))
    is_medicine: bool | None = field(default=None, metadata=field_options(alias="isMedicine"))


@dataclass(kw_only=True)
class KeywordSuggestion(DataClassORJSONMixin):
    """A suggested search term."""

    query: str
    display_text: str | None = field(default=None, metadata=field_options(alias="displayText"))


@dataclass(kw_only=True)
class BrandSuggestion(KeywordSuggestion):
    """A suggested brand."""

    link: str | None = None


@dataclass(kw_only=True)
class SearchSuggestions(DataClassORJSONMixin):
    """Suggestions for a search term that is being typed."""

    keywords: list[KeywordSuggestion] = field(default_factory=list)
    brands: list[BrandSuggestion] = field(default_factory=list)


@dataclass(kw_only=True)
class SortOption(DataClassORJSONMixin):
    """A way to sort the products of a search."""

    text: str | None = None
    friendly_url: str | None = field(default=None, metadata=field_options(alias="friendlyUrl"))
    selected: bool | None = None


@dataclass(kw_only=True)
class FacetValue(DataClassORJSONMixin):
    """A value of a facet; search with its friendly URL to filter on it."""

    id: str | None = None
    name: str | None = None
    count: int | None = None
    friendly_url: str | None = field(default=None, metadata=field_options(alias="friendlyUrl"))
    selected: bool | None = None


@dataclass(kw_only=True)
class Facet(DataClassORJSONMixin):
    """A filter on the products of a search."""

    key: str
    display_name: str | None = field(default=None, metadata=field_options(alias="displayName"))
    multi_select: bool | None = field(default=None, metadata=field_options(alias="multiSelect"))
    values: list[FacetValue] | None = None


@dataclass(kw_only=True)
class ProductSearch(DataClassORJSONMixin):
    """One page of a product search."""

    count: int
    start: int | None = None
    products: list[Product] = field(default_factory=list)
    sort_options: list[SortOption] | None = field(default=None, metadata=field_options(alias="sortOptions"))
    facets: list[Facet] | None = None
