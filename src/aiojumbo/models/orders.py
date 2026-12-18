"""Models for Jumbo orders, delivery slots and receipts."""

from dataclasses import dataclass, field
from enum import StrEnum

from mashumaro import field_options
from mashumaro.mixins.orjson import DataClassORJSONMixin

from aiojumbo.models.common import LoyaltyCard, Money, ResponseEnum
from aiojumbo.models.products import Product


class FulfilmentType(ResponseEnum):
    """Way an order is received."""

    COLLECTION = "COLLECTION"
    HOME_DELIVERY = "HOME_DELIVERY"
    UNKNOWN = "UNKNOWN"


class OrderStatusCategory(StrEnum):
    """Group of order statuses to list orders by."""

    OPEN = "OPEN"
    PROCESSING = "PROCESSING"
    CLOSED = "CLOSED"


class OrderStatus(ResponseEnum):
    """Status of an order."""

    ALLOCATED_TO_VAN = "ALLOCATED_TO_VAN"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    DISPATCHED = "DISPATCHED"
    NEW = "NEW"
    OPEN = "OPEN"
    PLACED = "PLACED"
    PLANNED_BUT_NOT_PICKED = "PLANNED_BUT_NOT_PICKED"
    READY_FOR_DELIVERY = "READY_FOR_DELIVERY"
    REJECTED = "REJECTED"
    RETRIEVAL_IN_PROGRESS = "RETRIEVAL_IN_PROGRESS"
    REVIEW_WITH_CUSTOMER = "REVIEW_WITH_CUSTOMER"
    UNCOLLECTED = "UNCOLLECTED"
    WAITING_CUSTOMER = "WAITING_CUSTOMER"
    NO_INITIAL_APPROVAL_RECEIVED_BEFORE_CUTOFF = "NO_INITIAL_APPROVAL_RECEIVED_BEFORE_CUTOFF"
    NO_UPDATE_APPROVAL_RECEIVED_BEFORE_CUTOFF = "NO_UPDATE_APPROVAL_RECEIVED_BEFORE_CUTOFF"
    ON_HOLD_FOR_INITIAL_APPROVAL = "ON_HOLD_FOR_INITIAL_APPROVAL"
    ON_HOLD_FOR_UPDATE_APPROVAL = "ON_HOLD_FOR_UPDATE_APPROVAL"
    UNKNOWN = "UNKNOWN"


class EtaState(ResponseEnum):
    """How close a delivery is."""

    PLANNED = "PLANNED"
    SEE_YOU_SOON = "SEE_YOU_SOON"
    ALMOST_THERE = "ALMOST_THERE"
    UNKNOWN = "UNKNOWN"


class ReceiptSource(ResponseEnum):
    """Where a receipt comes from."""

    CASHIER = "CASHIER"
    ONLINE = "ONLINE"
    UNKNOWN = "UNKNOWN"


@dataclass(kw_only=True)
class Address(DataClassORJSONMixin):
    """An address."""

    street: str | None = None
    postal_code: str | None = field(default=None, metadata=field_options(alias="postalCode"))
    house_number: str | None = field(default=None, metadata=field_options(alias="houseNumber"))
    addition: str | None = None
    city: str | None = None


@dataclass(kw_only=True)
class StoreLocation(DataClassORJSONMixin):
    """Location of a store."""

    address: Address | None = None


@dataclass(kw_only=True)
class Store(DataClassORJSONMixin):
    """A Jumbo store."""

    store_id: str | None = field(default=None, metadata=field_options(alias="storeId"))
    name: str | None = None
    location: StoreLocation | None = None


@dataclass(kw_only=True)
class OrderReservation(DataClassORJSONMixin):
    """Delivery slot of an order."""

    cutoff_date_time: str | None = field(default=None, metadata=field_options(alias="cutoffDateTime"))
    start_date_time: str | None = field(default=None, metadata=field_options(alias="startDateTime"))
    end_date_time: str | None = field(default=None, metadata=field_options(alias="endDateTime"))


@dataclass(kw_only=True)
class OrderSummary(DataClassORJSONMixin):
    """An order in a list of orders."""

    order_id: str = field(metadata=field_options(alias="orderId", deserialize=str))
    customer_id: str | None = field(default=None, metadata=field_options(alias="customerId"))
    delivery_date: str | None = field(default=None, metadata=field_options(alias="deliveryDate"))
    delivery_address: Address | None = field(default=None, metadata=field_options(alias="deliveryAddress"))
    reservation_id: str | None = field(default=None, metadata=field_options(alias="reservationId"))
    reservation: OrderReservation | None = None
    creation_time: str | None = field(default=None, metadata=field_options(alias="creationTime"))
    fulfilment_type: FulfilmentType | None = field(default=None, metadata=field_options(alias="fulfilmentType"))
    status: OrderStatus | None = None
    total_to_pay: Money | None = field(default=None, metadata=field_options(alias="totalToPay"))


@dataclass(kw_only=True)
class OrderPage(DataClassORJSONMixin):
    """A page of orders."""

    orders: list[OrderSummary] = field(default_factory=list)
    total_count: int | None = field(default=None, metadata=field_options(alias="totalCount"))
    page_count: int | None = field(default=None, metadata=field_options(alias="pageCount"))
    page: int | None = None
    total_pages: int | None = field(default=None, metadata=field_options(alias="totalPages"))
    has_next: bool | None = field(default=None, metadata=field_options(alias="hasNext"))
    has_previous: bool | None = field(default=None, metadata=field_options(alias="hasPrevious"))


@dataclass(kw_only=True)
class NextOrders(DataClassORJSONMixin):
    """The first order that can still be changed and the first order that is being processed."""

    editable: OrderSummary | None = None
    processing: OrderSummary | None = None


@dataclass(kw_only=True)
class PaymentLink(DataClassORJSONMixin):
    """Link to pay an order."""

    url: str | None = None
    is_authorized: bool | None = field(default=None, metadata=field_options(alias="isAuthorized"))


@dataclass(kw_only=True)
class FulfilmentData(DataClassORJSONMixin):
    """Where and when an order is delivered or collected."""

    reservation_id: str | None = field(default=None, metadata=field_options(alias="reservationId"))
    start_time: str | None = field(default=None, metadata=field_options(alias="startTime"))
    end_time: str | None = field(default=None, metadata=field_options(alias="endTime"))
    store_id: str | None = field(default=None, metadata=field_options(alias="storeId"))
    store: Store | None = field(default=None, metadata=field_options(alias="storeV2"))
    display_address: Address | None = field(default=None, metadata=field_options(alias="displayAddress"))


@dataclass(kw_only=True)
class OrderSubstitution(DataClassORJSONMixin):
    """Replacement of a product that was not available.

    On the line of the product that was not available, `substituted_by` holds the SKUs
    that replace it; on the line of a replacement, `substitute_for` holds the SKU it replaces.
    """

    substituted_by: list[str] | None = field(default=None, metadata=field_options(alias="substitutedBy"))
    substitute_for: str | None = field(default=None, metadata=field_options(alias="substituteFor"))


@dataclass(kw_only=True)
class OrderItem(DataClassORJSONMixin):
    """A product in an order."""

    sku: str
    line_number: int | None = field(default=None, metadata=field_options(alias="lineNumber"))
    quantity: float | None = None
    ordered_quantity: float | None = field(default=None, metadata=field_options(alias="orderedQuantity"))
    picked_quantity: float | None = field(default=None, metadata=field_options(alias="pickedQuantity"))
    unit: str | None = None
    line_price_ex_discount: Money | None = field(default=None, metadata=field_options(alias="linePriceExDiscount"))
    line_price_inc_discount: Money | None = field(default=None, metadata=field_options(alias="linePriceIncDiscount"))
    substitution: OrderSubstitution | None = None
    details: Product | None = None


@dataclass(kw_only=True)
class OrderProgress(DataClassORJSONMixin):
    """Progress of an order."""

    order_channel: str | None = field(default=None, metadata=field_options(alias="orderChannel"))
    cutoff_time: str | None = field(default=None, metadata=field_options(alias="cutoffTime"))
    status: OrderStatus | None = None
    collected_time: str | None = field(default=None, metadata=field_options(alias="collectedTime"))


@dataclass(kw_only=True)
class OrderProgressHelpers(DataClassORJSONMixin):
    """What the status of an order means."""

    has_passed_cutoff_time: bool | None = field(default=None, metadata=field_options(alias="hasPassedCutoffTime"))
    is_cancelled: bool | None = field(default=None, metadata=field_options(alias="isCancelled"))
    is_completed: bool | None = field(default=None, metadata=field_options(alias="isCompleted"))
    is_closed: bool | None = field(default=None, metadata=field_options(alias="isClosed"))
    is_editable: bool | None = field(default=None, metadata=field_options(alias="isEditable"))
    is_ready_for_delivery: bool | None = field(default=None, metadata=field_options(alias="isReadyForDelivery"))


@dataclass(kw_only=True)
class OrderDeposit(DataClassORJSONMixin):
    """Deposit on an order."""

    total_deposit: Money | None = field(default=None, metadata=field_options(alias="totalDeposit"))


@dataclass(kw_only=True)
class OrderDiscounts(DataClassORJSONMixin):
    """Discounts on an order."""

    total_discounts: Money | None = field(default=None, metadata=field_options(alias="totalDiscounts"))


@dataclass(kw_only=True)
class OrderTotals(DataClassORJSONMixin):
    """Totals of an order."""

    total_to_pay: Money | None = field(default=None, metadata=field_options(alias="totalToPay"))
    shipping_costs: Money | None = field(default=None, metadata=field_options(alias="shippingCosts"))
    item_total: Money | None = field(default=None, metadata=field_options(alias="itemTotal"))
    deposit: OrderDeposit | None = None
    discounts: OrderDiscounts | None = None


@dataclass(kw_only=True)
class Order(DataClassORJSONMixin):
    """An order with its products."""

    order_id: str = field(metadata=field_options(alias="orderId", deserialize=str))
    customer_id: str | None = field(default=None, metadata=field_options(alias="customerId"))
    delivery_date: str | None = field(default=None, metadata=field_options(alias="deliveryDate"))
    fulfilment_type: FulfilmentType | None = field(default=None, metadata=field_options(alias="fulfilmentType"))
    has_age_restricted_items: bool | None = field(default=None, metadata=field_options(alias="hasAgeRestrictedItems"))
    payment_link: PaymentLink | None = field(default=None, metadata=field_options(alias="paymentLink"))
    fulfilment_data: FulfilmentData | None = field(default=None, metadata=field_options(alias="fulfilmentData"))
    payment_method: str | None = field(default=None, metadata=field_options(alias="paymentMethod"))
    items: list[OrderItem] = field(default_factory=list)
    progress: OrderProgress | None = None
    progress_helpers: OrderProgressHelpers | None = field(default=None, metadata=field_options(alias="progressHelpers"))
    totals: OrderTotals | None = field(default=None, metadata=field_options(alias="calculatedTotals"))


@dataclass(kw_only=True)
class EtaWindow(DataClassORJSONMixin):
    """Window in which a delivery is expected."""

    start_date_time: str | None = field(default=None, metadata=field_options(alias="startDateTime"))
    end_date_time: str | None = field(default=None, metadata=field_options(alias="endDateTime"))


@dataclass(kw_only=True)
class OrderEta(DataClassORJSONMixin):
    """Expected time of arrival of a home delivery."""

    estimated_delivery_window: EtaWindow | None = field(default=None, metadata=field_options(alias="estimatedDeliveryWindow"))
    number_of_stops_ahead: int | None = field(default=None, metadata=field_options(alias="numberOfStopsAhead"))
    state: EtaState | None = None


@dataclass(kw_only=True)
class ReservedDeliveryPeriod(DataClassORJSONMixin):
    """A reserved delivery slot."""

    reservation_id: str | None = field(default=None, metadata=field_options(alias="reservationId"))
    order_id: str | None = field(default=None, metadata=field_options(alias="orderId"))
    delivery_period_id: str | None = field(default=None, metadata=field_options(alias="deliveryPeriodId"))
    start_date_time: str | None = field(default=None, metadata=field_options(alias="startDateTime"))
    end_date_time: str | None = field(default=None, metadata=field_options(alias="endDateTime"))
    expiration_date_time: str | None = field(default=None, metadata=field_options(alias="expirationDateTime"))
    cutoff_date_time: str | None = field(default=None, metadata=field_options(alias="cutoffDateTime"))
    fulfilment_type: FulfilmentType | None = field(default=None, metadata=field_options(alias="fulfilmentType"))
    source: str | None = None
    store_sap_id: str | None = field(default=None, metadata=field_options(alias="storeSapId"))
    price_ex_discount: Money | None = field(default=None, metadata=field_options(alias="priceExDiscount"))
    price_inc_discount: Money | None = field(default=None, metadata=field_options(alias="priceIncDiscount"))
    shipping_costs: Money | None = field(default=None, metadata=field_options(alias="shippingCosts"))


@dataclass(kw_only=True)
class ReservedDeliveryPeriods(DataClassORJSONMixin):
    """Reserved delivery slots: of placed orders (confirmed) and of the basket (open)."""

    confirmed: list[ReservedDeliveryPeriod] = field(default_factory=list)
    open: list[ReservedDeliveryPeriod] = field(default_factory=list)


@dataclass(kw_only=True)
class CheckoutSession(DataClassORJSONMixin):
    """The checkout in progress: how and when the basket will be received."""

    customer_id: str | None = field(default=None, metadata=field_options(alias="customerId"))
    delivery_address: Address | None = field(default=None, metadata=field_options(alias="deliveryAddress"))
    fulfilment_type: FulfilmentType | None = field(default=None, metadata=field_options(alias="fulfilmentType"))
    delivery_period: ReservedDeliveryPeriod | None = field(default=None, metadata=field_options(alias="deliveryPeriod"))
    home_delivery_store: Store | None = field(default=None, metadata=field_options(alias="homeDeliveryStoreV2"))
    collection_store: Store | None = field(default=None, metadata=field_options(alias="collectionStoreV2"))
    voucher_codes: list[str] | None = field(default=None, metadata=field_options(alias="voucherCodes"))


@dataclass(kw_only=True)
class DeliveryPeriod(DataClassORJSONMixin):
    """A delivery slot that can be chosen."""

    available: bool | None = None
    price_ex_discount: Money | None = field(default=None, metadata=field_options(alias="priceExDiscount"))
    price_inc_discount: Money | None = field(default=None, metadata=field_options(alias="priceIncDiscount"))
    start_date_time: str | None = field(default=None, metadata=field_options(alias="startDateTime"))
    end_date_time: str | None = field(default=None, metadata=field_options(alias="endDateTime"))
    cutoff_date_time: str | None = field(default=None, metadata=field_options(alias="cutoffDateTime"))
    tags: list[str] | None = None
    primary_tag: str | None = field(default=None, metadata=field_options(alias="primaryTag"))


@dataclass(kw_only=True)
class DeliveryDay(DataClassORJSONMixin):
    """The delivery slots of one day."""

    date: str
    has_available_delivery_periods: bool | None = field(default=None, metadata=field_options(alias="hasAvailableDeliveryPeriods"))
    highest_price: Money | None = field(default=None, metadata=field_options(alias="highestPrice"))
    lowest_price: Money | None = field(default=None, metadata=field_options(alias="lowestPrice"))
    delivery_periods: list[DeliveryPeriod] = field(default_factory=list, metadata=field_options(alias="deliveryPeriods"))


@dataclass(kw_only=True)
class StoreReceipt(DataClassORJSONMixin):
    """A receipt in the list of receipts."""

    transaction_id: str = field(metadata=field_options(alias="transactionId"))
    purchase_end_on: str | None = field(default=None, metadata=field_options(alias="purchaseEndOn"))
    receipt_source: ReceiptSource | None = field(default=None, metadata=field_options(alias="receiptSource"))
    store: Store | None = None
    point_balance: float | None = field(default=None, metadata=field_options(alias="pointBalance"))


@dataclass(kw_only=True)
class ReceiptOverview(DataClassORJSONMixin):
    """A page of receipts."""

    receipts: list[StoreReceipt] = field(default_factory=list)
    total_results: int | None = field(default=None, metadata=field_options(alias="totalResults"))
    page_size: int | None = field(default=None, metadata=field_options(alias="pageSize"))
    current_page: int | None = field(default=None, metadata=field_options(alias="currentPage"))


@dataclass(kw_only=True)
class OrdersAndReceipts(DataClassORJSONMixin):
    """Closed online orders and receipts, one page of each."""

    store_receipts: ReceiptOverview | None = field(default=None, metadata=field_options(alias="storeReceipts"))
    online_orders: OrderPage | None = field(default=None, metadata=field_options(alias="onlineOrders"))


@dataclass(kw_only=True)
class ReceiptPoints(DataClassORJSONMixin):
    """Loyalty points of a receipt."""

    earned: float | None = None
    new_balance: float | None = field(default=None, metadata=field_options(alias="newBalance"))
    old_balance: float | None = field(default=None, metadata=field_options(alias="oldBalance"))
    redeemed: float | None = None


@dataclass(kw_only=True)
class ReceiptImage(DataClassORJSONMixin):
    """Content of a receipt.

    `image` is the print layout of the receipt as a JSON string, as Jumbo sends it.
    """

    image: str | None = None
    type: str | None = None
    receipt_points: ReceiptPoints | None = field(default=None, metadata=field_options(alias="receiptPoints"))


@dataclass(kw_only=True)
class ReceiptCustomer(DataClassORJSONMixin):
    """Customer on a receipt."""

    customer_id: str | None = field(default=None, metadata=field_options(alias="customerId"))
    loyalty_card: LoyaltyCard | None = field(default=None, metadata=field_options(alias="loyaltyCard"))


@dataclass(kw_only=True)
class Receipt(DataClassORJSONMixin):
    """A receipt."""

    receipt_image: ReceiptImage | None = field(default=None, metadata=field_options(alias="receiptImage"))
    store: Store | None = None
    purchase_end_on: str | None = field(default=None, metadata=field_options(alias="purchaseEndOn"))
    receipt_source: ReceiptSource | None = field(default=None, metadata=field_options(alias="receiptSource"))
    customer_details: ReceiptCustomer | None = field(default=None, metadata=field_options(alias="customerDetails"))
