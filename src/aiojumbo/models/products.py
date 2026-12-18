"""Models for Jumbo products."""

from dataclasses import dataclass, field

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin


@dataclass(kw_only=True)
class PricePerUnit(DataClassORJSONMixin):
    """Price per unit, in cents."""

    price: int
    unit: str | None = None


@dataclass(kw_only=True)
class Price(DataClassORJSONMixin):
    """Price of a product, in cents."""

    price: int
    promo_price: int | None = field(default=None, metadata=field_options(alias="promoPrice"))
    price_per_unit: PricePerUnit | None = field(default=None, metadata=field_options(alias="pricePerUnit"))


@dataclass(kw_only=True)
class Availability(DataClassORJSONMixin):
    """Availability of a product."""

    availability: str | None = None
    is_available: bool | None = field(default=None, metadata=field_options(alias="isAvailable"))
    label: str | None = None
    reason: str | None = None


@dataclass(kw_only=True)
class AssortmentEligibility(DataClassORJSONMixin):
    """Whether a product can be ordered."""

    orderable: bool | None = None
    orderability_status: str | None = field(default=None, metadata=field_options(alias="orderabilityStatus"))


@dataclass(kw_only=True)
class QuantityDetails(DataClassORJSONMixin):
    """Quantities a product can be ordered in."""

    min_amount: float | None = field(default=None, metadata=field_options(alias="minAmount"))
    max_amount: float | None = field(default=None, metadata=field_options(alias="maxAmount"))
    step_amount: float | None = field(default=None, metadata=field_options(alias="stepAmount"))
    default_amount: float | None = field(default=None, metadata=field_options(alias="defaultAmount"))


@dataclass(kw_only=True)
class ProductCategory(DataClassORJSONMixin):
    """A category a product is in."""

    id: str | None = None
    name: str | None = None
    path: str | None = None


@dataclass(kw_only=True)
class Product(DataClassORJSONMixin):
    """A product."""

    sku: str
    title: str
    brand: str | None = None
    subtitle: str | None = None
    image: str | None = None
    link: str | None = None
    in_assortment: bool | None = field(default=None, metadata=field_options(alias="inAssortment"))
    assortment_eligibility: AssortmentEligibility | None = field(default=None, metadata=field_options(alias="assortmentEligibility"))
    availability: Availability | None = None
    price: Price | None = None
    quantity_details: QuantityDetails | None = field(default=None, metadata=field_options(alias="quantityDetails"))
    root_category: str | None = field(default=None, metadata=field_options(alias="rootCategory"))
    categories: list[ProductCategory] | None = None

    @property
    def orderable(self) -> bool:
        """Return whether the product can be added to the basket."""
        return self.assortment_eligibility is not None and self.assortment_eligibility.orderable is True
