"""Models for the Jumbo API."""

from dataclasses import dataclass, field
from enum import StrEnum

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin


class BasketType(StrEnum):
    """Type of basket."""

    ECOMMERCE = "ECOMMERCE"
    AMEND_ORDER = "AMENDORDER"


@dataclass(kw_only=True)
class Tokens(DataClassORJSONMixin):
    """Tokens of a Jumbo login.

    Store these after every change: Jumbo replaces the refresh token on each refresh.
    """

    access_token: str
    refresh_token: str
    expires_at: float
    customer_id: str | None = None


@dataclass(kw_only=True)
class AuthorizationRequest:
    """A login the user has to complete in a browser."""

    url: str
    state: str
    code_verifier: str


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

    @property
    def orderable(self) -> bool:
        """Return whether the product can be added to the basket."""
        return self.assortment_eligibility is not None and self.assortment_eligibility.orderable is True


@dataclass(kw_only=True)
class SearchResult(DataClassORJSONMixin):
    """Result of a product search."""

    count: int
    products: list[Product] = field(default_factory=list)


@dataclass(kw_only=True)
class Money(DataClassORJSONMixin):
    """An amount of money."""

    amount: float
    currency: str | None = None


@dataclass(kw_only=True)
class BasketDiscounts(DataClassORJSONMixin):
    """Discounts on a basket."""

    total_discounts: Money | None = field(default=None, metadata=field_options(alias="totalDiscounts"))


@dataclass(kw_only=True)
class BasketDeposit(DataClassORJSONMixin):
    """Deposit on a basket."""

    total_deposit: Money | None = field(default=None, metadata=field_options(alias="totalDeposit"))


@dataclass(kw_only=True)
class BasketTotals(DataClassORJSONMixin):
    """Totals of a basket."""

    item_total: Money | None = field(default=None, metadata=field_options(alias="itemTotal"))
    total_to_pay: Money | None = field(default=None, metadata=field_options(alias="totalToPay"))
    discounts: BasketDiscounts | None = None
    deposit: BasketDeposit | None = None


@dataclass(kw_only=True)
class MinimumOrderValue(DataClassORJSONMixin):
    """Minimum order value for one way of receiving the order."""

    is_reached: bool | None = field(default=None, metadata=field_options(alias="isReached"))
    minimum_order_value: Money | None = field(default=None, metadata=field_options(alias="minimumOrderValue"))


@dataclass(kw_only=True)
class CheckoutMinimumOrderValue(DataClassORJSONMixin):
    """Minimum order values for home delivery and collection."""

    home_delivery: MinimumOrderValue | None = field(default=None, metadata=field_options(alias="homeDelivery"))
    collection: MinimumOrderValue | None = None


@dataclass(kw_only=True)
class BasketCalculation(DataClassORJSONMixin):
    """Calculation of a basket."""

    totals: BasketTotals | None = None
    minimum_order_value: CheckoutMinimumOrderValue | None = field(default=None, metadata=field_options(alias="checkoutMinimumOrderValue"))


@dataclass(kw_only=True)
class BasketLine(DataClassORJSONMixin):
    """A line in a basket."""

    id: str
    sku: str
    quantity: float
    details: Product | None = None


@dataclass(kw_only=True)
class Basket(DataClassORJSONMixin):
    """A basket."""

    id: str
    type: str | None = None
    total_product_count: float | None = field(default=None, metadata=field_options(alias="totalProductCount"))
    lines: list[BasketLine] = field(default_factory=list)
    calculation: BasketCalculation | None = None

    def line_for_sku(self, sku: str) -> BasketLine | None:
        """Return the basket line of a product, if it is in the basket."""
        return next((line for line in self.lines if line.sku == sku), None)
