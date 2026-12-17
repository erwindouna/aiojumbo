"""Models for the Jumbo basket."""

from dataclasses import dataclass, field
from enum import StrEnum

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.common import Money
from aiojumbo.models.products import Product


class BasketType(StrEnum):
    """Type of basket."""

    ECOMMERCE = "ECOMMERCE"
    AMEND_ORDER = "AMENDORDER"


@dataclass(frozen=True, kw_only=True)
class NewBasketLine:
    """A product to add to the basket as a new line."""

    sku: str
    quantity: int = 1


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
