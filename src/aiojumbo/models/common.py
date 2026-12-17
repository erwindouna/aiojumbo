"""Models shared by several parts of the Jumbo API."""

from dataclasses import dataclass
from decimal import Decimal

from mashumaro.mixins.orjson import DataClassORJSONMixin


@dataclass(kw_only=True)
class Money(DataClassORJSONMixin):
    """An amount of money, in euros."""

    amount: Decimal
    currency: str | None = None


@dataclass(kw_only=True)
class LoyaltyCard(DataClassORJSONMixin):
    """Loyalty card (Jumbo Extra's) of a customer."""

    number: str | None = None
