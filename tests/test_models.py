"""Tests for the Jumbo models."""

import logging
from typing import TYPE_CHECKING

import pytest

from aiojumbo.models.account import AddressType
from aiojumbo.models.customer import PackingState
from aiojumbo.models.orders import EtaState, FulfilmentType, Order, OrderStatus, ReceiptSource

if TYPE_CHECKING:
    from aiojumbo.models.common import ResponseEnum


@pytest.mark.parametrize("enum", [AddressType, EtaState, FulfilmentType, OrderStatus, PackingState, ReceiptSource])
def test_unknown_enum_value(enum: type[ResponseEnum], caplog: pytest.LogCaptureFixture) -> None:
    """Test a value Jumbo added becomes UNKNOWN and is logged."""
    with caplog.at_level(logging.WARNING):
        assert enum("SOMETHING_NEW") is enum["UNKNOWN"]
    assert f"Unknown {enum.__name__} value from Jumbo: SOMETHING_NEW" in caplog.text


def test_order_with_unknown_fulfilment_type() -> None:
    """Test an order with a fulfilment type this library does not know still loads."""
    assert Order.from_dict({"orderId": 1, "fulfilmentType": "LOCKER"}).fulfilment_type is FulfilmentType.UNKNOWN
