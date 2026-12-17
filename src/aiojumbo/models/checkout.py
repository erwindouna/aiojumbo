"""Models for the Jumbo checkout and for changing placed orders."""

from dataclasses import dataclass, field
from enum import StrEnum

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.orders import Address, FulfilmentType, ReservedDeliveryPeriod, Store


class CheckoutErrorReason(StrEnum):
    """Reasons of a `JumboCheckoutError`.

    The first group are reason codes from Jumbo. For the others Jumbo only gives a message, which is matched the way the Jumbo app does.
    """

    ORDER_PAST_CUTOFF = "ORDER_PAST_CUTOFF"
    ORDER_CLOSED = "ORDER_CLOSED"
    ORDER_NOT_FOUND = "ORDER_NOT_FOUND"
    AMEND_ORDER_BASKET_EXISTS = "AMEND_ORDER_BASKET_EXISTS"
    MOV_NOT_REACHED = "MOV_NOT_REACHED"
    CREDIT_WORTHINESS_EXCEEDED = "CREDIT_WORTHINESS_EXCEEDED"

    RESERVATION_FAILED = "RESERVATION_FAILED"
    RESERVATION_EXPIRED = "RESERVATION_EXPIRED"
    CUSTOMER_NOT_SUPPORTED = "CUSTOMER_NOT_SUPPORTED"
    CREDIT_WORTHINESS_FAILED = "CREDIT_WORTHINESS_FAILED"


@dataclass(kw_only=True)
class CheckoutStore(DataClassORJSONMixin):
    """A store that can deliver an order on a day."""

    sap_store_id: str = field(metadata=field_options(alias="sapStoreID"))
    address_name: str | None = field(default=None, metadata=field_options(alias="addressName"))
    distance: float | str | None = None
    address: Address | None = None


@dataclass(kw_only=True)
class PickupStore(Store):
    """A store or pick-up point where an order can be collected, with its distance in kilometres."""

    distance: float | None = field(default=None, metadata=field_options(deserialize=float))


@dataclass(kw_only=True)
class PlacedOrder(DataClassORJSONMixin):
    """An order that was just placed."""

    order_id: str = field(metadata=field_options(alias="orderId", deserialize=str))
    fulfilment_type: FulfilmentType | None = field(default=None, metadata=field_options(alias="fulfilmentType"))
    delivery_period: ReservedDeliveryPeriod | None = field(default=None, metadata=field_options(alias="deliveryPeriod"))
    store: Store | None = field(default=None, metadata=field_options(alias="storeV2"))


@dataclass(kw_only=True)
class OrderCheckoutSession(DataClassORJSONMixin):
    """The delivery slot and store of a placed order while they are being changed."""

    delivery_period: ReservedDeliveryPeriod | None = field(default=None, metadata=field_options(alias="deliveryPeriod"))
    home_delivery_store: Store | None = field(default=None, metadata=field_options(alias="homeDeliveryStoreV2"))
    collection_store: Store | None = field(default=None, metadata=field_options(alias="collectionStoreV2"))
