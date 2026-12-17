"""Models shared by several parts of the Jumbo API."""

import logging
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Self

from mashumaro.mixins.orjson import DataClassORJSONMixin

_LOGGER = logging.getLogger(__name__)


class ResponseEnum(StrEnum):
    """Enum for values Jumbo sends, with `UNKNOWN` for values this library does not know."""

    @classmethod
    def _missing_(cls, value: object) -> Self:
        """Return `UNKNOWN` instead of failing on a value Jumbo added."""
        _LOGGER.warning("Unknown %s value from Jumbo: %s", cls.__name__, value)
        return cls["UNKNOWN"]


@dataclass(kw_only=True)
class Money(DataClassORJSONMixin):
    """An amount of money, in euros."""

    amount: Decimal
    currency: str | None = None


@dataclass(kw_only=True)
class LoyaltyCard(DataClassORJSONMixin):
    """Loyalty card (Jumbo Extra's) of a customer."""

    number: str | None = None
