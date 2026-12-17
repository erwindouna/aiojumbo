"""Orders, delivery slots and receipts of the Jumbo API."""

from aiojumbo.client import JumboClient
from aiojumbo.models.orders import (
    CheckoutSession,
    DeliveryDay,
    NextOrders,
    Order,
    OrderEta,
    OrderPage,
    OrdersAndReceipts,
    OrderStatusCategory,
    OrderSummary,
    Receipt,
    ReservedDeliveryPeriods,
)
from aiojumbo.queries import orders as queries

RECEIPTS_PAGE_SIZE = 10


def _first_order(page: dict[str, list[dict[str, object]]] | None) -> OrderSummary | None:
    return OrderSummary.from_dict(page["orders"][0]) if page and page["orders"] else None


class OrdersMixin(JumboClient):
    """Read orders, delivery slots and receipts."""

    async def get_orders(self, status_category: OrderStatusCategory = OrderStatusCategory.OPEN, *, offset: int = 0, limit: int = 5) -> OrderPage:
        """Return the orders of a status category: the ones that can be changed (open), are on their way (processing), or closed."""
        order_input = {
            "offset": offset,
            "limit": limit,
            "statusCategory": status_category,
            "direction": "ASC" if status_category is OrderStatusCategory.OPEN else "DESC",
            "sortBy": "DELIVERY_DATE",
        }
        data = await self._graphql("orders", "OrdersPageOrders", queries.ORDERS, {"input": order_input}, authenticated=True)
        return OrderPage.from_dict(data["ordersV2"])

    async def get_next_orders(self) -> NextOrders:
        """Return the first order that can still be changed and the first order that is being processed."""
        data = await self._graphql("orders", "RocOrders", queries.NEXT_ORDERS, {}, authenticated=True)
        return NextOrders(editable=_first_order(data["editableOrders"]), processing=_first_order(data["processingOrders"]))

    async def get_order(self, order_id: int | str) -> Order | None:
        """Return an order with its products, or None when it does not exist."""
        data = await self._graphql("orders", "OrderPagesOrder", queries.ORDER, {"orderId": int(order_id)}, authenticated=True)
        return Order.from_dict(data["order"]) if data["order"] else None

    async def get_order_eta(self, order_id: int | str) -> OrderEta | None:
        """Return when a home delivery is expected, or None when Jumbo has no estimate for the order (yet)."""
        data = await self._graphql("orders", "GetEta", queries.ORDER_ETA, {"orderId": str(order_id)}, authenticated=True)
        result = data["getEtaDeliveryWindow"]
        return OrderEta.from_dict(result) if result and result["__typename"] == "EtaDeliveryWindowResponseSuccess" else None

    async def get_reserved_delivery_periods(self) -> ReservedDeliveryPeriods:
        """Return the reserved delivery slots: of placed orders (confirmed) and of the basket (open)."""
        data = await self._graphql("basket", "BasketPageReservedDeliveryPeriods", queries.RESERVED_DELIVERY_PERIODS, {}, authenticated=True)
        return ReservedDeliveryPeriods.from_dict(data["reservedDeliveryPeriods"])

    async def get_checkout_session(self) -> CheckoutSession | None:
        """Return the checkout in progress, or None when there is none."""
        data = await self._graphql("checkout", "CheckoutSession", queries.CHECKOUT_SESSION, {}, authenticated=True)
        return CheckoutSession.from_dict(data["checkoutSession"]) if data["checkoutSession"] else None

    async def get_delivery_periods(self) -> list[DeliveryDay]:
        """Return the delivery slots that can be chosen, per day, for the address or store of the checkout session."""
        data = await self._graphql("checkout", "CheckoutDeliveryPeriods", queries.DELIVERY_PERIODS, {}, authenticated=True)
        return [DeliveryDay.from_dict(day) for day in data["checkoutDeliveryPeriods"] or []]

    async def get_orders_and_receipts(self, page: int = 0) -> OrdersAndReceipts:
        """Return a page (the first is 0) of closed online orders and of receipts."""
        variables = {
            "ordersInput": {
                "offset": page * RECEIPTS_PAGE_SIZE,
                "limit": RECEIPTS_PAGE_SIZE,
                "direction": "DESC",
                "sortBy": "DELIVERY_DATE",
                "statusCategory": OrderStatusCategory.CLOSED,
            },
            "page": page,
            "pageSize": RECEIPTS_PAGE_SIZE,
        }
        data = await self._graphql("orders", "OnlineOrdersAndStoreReceipts", queries.ORDERS_AND_RECEIPTS, variables, authenticated=True)
        return OrdersAndReceipts.from_dict(data)

    async def get_receipt(self, transaction_id: str) -> Receipt | None:
        """Return a receipt, or None when it does not exist; its print layout is not parsed."""
        data = await self._graphql("orders", "GetDigitalReceipt", queries.RECEIPT, {"transactionId": transaction_id}, authenticated=True)
        return Receipt.from_dict(data["receipt"]) if data["receipt"] else None
