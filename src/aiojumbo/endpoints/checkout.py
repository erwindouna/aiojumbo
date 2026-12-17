"""Checkout of the Jumbo API: place, cancel and change orders."""

import re
from typing import Any

from aiojumbo.const import ORDER_CHANNEL
from aiojumbo.endpoints.basket import BasketMixin
from aiojumbo.exceptions import JumboCheckoutError, JumboResponseError
from aiojumbo.models.basket import Basket, BasketType
from aiojumbo.models.checkout import CheckoutErrorReason, CheckoutStore, OrderCheckoutSession, PickupStore, PlacedOrder
from aiojumbo.models.common import Money
from aiojumbo.models.orders import Address, CheckoutSession, DeliveryDay, FulfilmentType
from aiojumbo.queries import checkout as queries

PICKUP_LOCATION_TYPES = ["PICK_UP_POINT", "SUPERMARKET_PICK_UP_POINT"]

# Checkout errors only have a message, which the Jumbo app matches with these patterns
_MESSAGE_REASONS = (
    (re.compile(r"Reservation failed with .+"), CheckoutErrorReason.RESERVATION_FAILED),
    (
        re.compile(r"(Could not confirm reservation .+|A reservation was found .+ but cannot be confirmed .+|Reservation expired for .+)"),
        CheckoutErrorReason.RESERVATION_EXPIRED,
    ),
    (re.compile(r"Customer .+ not .+ supported"), CheckoutErrorReason.CUSTOMER_NOT_SUPPORTED),
    (re.compile(r"Creditworthiness check failed .+"), CheckoutErrorReason.CREDIT_WORTHINESS_FAILED),
)


def _upstream_message(errors: list[dict[str, Any]]) -> str | None:
    for error in errors:
        match error:
            case {"extensions": {"response": {"body": {"message": str() as message}}}}:
                return message
    return None


def _money(value: dict[str, Any] | None) -> Money | None:
    return Money.from_dict(value) if value else None


class CheckoutMixin(BasketMixin):
    """Place an order from the basket, and cancel or change a placed order."""

    async def _checkout_graphql(
        self,
        domain: str,
        operation: str,
        query: str,
        variables: dict[str, Any],
        *,
        authenticated: bool = True,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        try:
            return await self._graphql(domain, operation, query, variables, authenticated=authenticated, extra_headers=extra_headers)
        except JumboResponseError as err:
            if (message := _upstream_message(err.errors)) is None:
                raise
            reason = next((reason for pattern, reason in _MESSAGE_REASONS if pattern.search(message)), None)
            raise JumboCheckoutError(reason, message) from err

    async def _session_mutation(self, operation: str, query: str, field: str, mutation_input: dict[str, Any]) -> CheckoutSession:
        data = await self._checkout_graphql("checkout", operation, query, {"input": mutation_input})
        return CheckoutSession.from_dict(data[field]["session"])

    async def retrieve_checkout_session(self) -> CheckoutSession:
        """Start the checkout, or continue the one in progress; Jumbo fills in the address of the profile."""
        return await self._session_mutation("CheckoutRetrieveSession", queries.RETRIEVE_SESSION, "createCheckoutSession", {"autofillSession": True})

    async def set_checkout_address(self, postal_code: str, house_number: int | str, street: str, city: str, addition: str = "") -> Address:
        """Set the delivery address of the checkout; this resets the fulfilment type, the store and the delivery slot."""
        address = {
            "postalCode": postal_code.replace(" ", "").upper(),
            "houseNumber": str(house_number),
            "addition": addition.upper(),
            "street": street,
            "city": city,
        }
        data = await self._checkout_graphql("checkout", "CheckoutSaveAddress", queries.SAVE_ADDRESS, {"input": address})
        return Address.from_dict(data["saveAddressToCheckoutSession"]["address"])

    async def check_postal_code(self, postal_code: str) -> bool:
        """Return whether Jumbo delivers at home in a postal code; works without a login."""
        data = await self._checkout_graphql(
            "checkout", "CheckoutCheckPostalCode", queries.CHECK_POSTAL_CODE, {"postalCode": postal_code}, authenticated=False
        )
        return bool(data["checkPostalCode"]["homeDeliveryAvailable"])

    async def set_fulfilment_type(self, fulfilment_type: FulfilmentType) -> FulfilmentType:
        """Choose home delivery or collection; this resets the delivery slot."""
        data = await self._checkout_graphql(
            "checkout", "CheckoutSaveFulfilmentType", queries.SAVE_FULFILMENT_TYPE, {"input": {"fulfilmentType": fulfilment_type}}
        )
        return FulfilmentType(data["saveFulfilmentTypeToCheckoutSession"]["fulfilmentType"])

    async def get_checkout_stores(
        self, delivery_date: str, postal_code: str, *, fulfilment_type: FulfilmentType = FulfilmentType.HOME_DELIVERY
    ) -> list[CheckoutStore]:
        """Return the stores that can deliver on a day (the `date` of a `DeliveryDay`); empty when none can."""
        stores_input = {"deliveryDate": delivery_date, "fulfilmentType": fulfilment_type, "postalCode": postal_code}
        data = await self._checkout_graphql("checkout", "CheckoutStores", queries.STORES, {"input": stores_input})
        return [CheckoutStore.from_dict(store) for store in data["checkoutStores"] or []]

    async def get_pickup_stores(self, latitude: float | str, longitude: float | str) -> list[PickupStore]:
        """Return the stores and pick-up points near a location where an order can be collected; works without a login."""
        stores_input = {"latitude": str(latitude), "longitude": str(longitude), "locationTypes": PICKUP_LOCATION_TYPES}
        data = await self._checkout_graphql("checkout", "StoresByCoordinates", queries.PICKUP_STORES, {"input": stores_input}, authenticated=False)
        return [PickupStore.from_dict(store) for store in data["storesByCoordinates"]["stores"] or []]

    async def set_checkout_store(self, store_id: str) -> CheckoutSession:
        """Choose the store that delivers (`sap_store_id` of a `CheckoutStore`) or where the order is collected (`store_id`)."""
        return await self._session_mutation("CheckoutSetStore", queries.SET_STORE, "saveStoreToCheckoutSession", {"storeId": store_id})

    async def reserve_delivery_period(self, start_date_time: str, end_date_time: str) -> CheckoutSession:
        """Reserve a delivery slot, with the start and end of a `DeliveryPeriod`; the session tells until when it is held."""
        return await self._session_mutation(
            "ReserveCheckoutDeliveryPeriod",
            queries.RESERVE_DELIVERY_PERIOD,
            "reserveCheckoutDeliveryPeriod",
            {"startDateTime": start_date_time, "endDateTime": end_date_time},
        )

    async def set_prereserved_delivery_period(self, reservation_id: str, store_id: str) -> CheckoutSession:
        """Use a slot that was reserved earlier (an open one of `get_reserved_delivery_periods`, with its `store_sap_id`)."""
        return await self._session_mutation(
            "CheckoutSetPrereservedDeliveryPeriod",
            queries.SET_PRERESERVED_DELIVERY_PERIOD,
            "setCheckoutPrereservedDeliveryPeriod",
            {"reservationId": reservation_id, "storeId": store_id},
        )

    async def set_voucher_codes(self, codes: list[str]) -> list[str]:
        """Add voucher codes to the checkout and return all its codes; Jumbo does not check here that a code is valid."""
        data = await self._checkout_graphql("checkout", "CheckoutSaveVoucherCodes", queries.SAVE_VOUCHER_CODES, {"input": {"voucherCodes": codes}})
        return list(data["saveVoucherCodesToCheckoutSession"]["voucherCodes"] or [])

    async def remove_voucher_codes(self, codes: list[str]) -> list[str]:
        """Remove voucher codes from the checkout and return the codes that are left."""
        data = await self._checkout_graphql(
            "checkout", "CheckoutRemoveVoucherCodes", queries.REMOVE_VOUCHER_CODES, {"input": {"voucherCodes": codes}}
        )
        return list(data["removeVoucherCodesFromCheckoutSession"]["voucherCodes"] or [])

    async def delete_checkout_session(self) -> bool:
        """Stop the checkout, which releases the reserved delivery slot; return whether there was one."""
        data = await self._checkout_graphql("checkout", "DeleteCheckoutSession", queries.DELETE_SESSION, {})
        return bool(data["deleteCheckoutSession"]["deleted"])

    async def place_order(self) -> PlacedOrder:
        """Place the order: the basket, with the address, store and delivery slot of the checkout; it is paid on delivery or collection."""
        data = await self._checkout_graphql("checkout", "PlaceOrder", queries.PLACE_ORDER, {"input": {"orderChannel": ORDER_CHANNEL}})
        return PlacedOrder.from_dict(data["checkoutPlaceOrder"]["order"])

    async def cancel_order(self, order_id: int | str) -> None:
        """Cancel a placed order; this cannot be undone."""
        data = await self._checkout_graphql(
            "orders", "OrderCancel", queries.CANCEL_ORDER, {"input": {"orderId": int(order_id)}}, extra_headers={"jmb-order-channel": ORDER_CHANNEL}
        )
        result = data["orderCancel"]
        if not result["success"]:
            error = result.get("error") or {}
            raise JumboCheckoutError(error.get("reason"), error.get("errorMessage"))

    async def start_order_amendment(self, order_id: int | str, *, include_ecommerce_basket: bool) -> Basket:
        """Start changing the products of a placed order and return its basket, with or without the products of the shopping basket.

        Change it with the basket methods and `basket_type=BasketType.AMEND_ORDER`, then save or discard the amendment.
        """
        variables = {
            "input": {"orderId": int(order_id), "includeEcommerceBasket": include_ecommerce_basket},
            "orderChannel": ORDER_CHANNEL,
            "customerId": self.tokens.customer_id if self.tokens else None,
        }
        data = await self._checkout_graphql("basket", "CreateBasket", queries.CREATE_AMEND_BASKET, variables)
        result = data["createAmendOrderBasket"]
        if "id" not in result:
            raise JumboCheckoutError(result.get("reason"), result.get("errorMessage"))
        return Basket.from_dict(result)

    async def save_order_amendment(self) -> None:
        """Save the changed products to the order that is being amended."""
        data = await self._checkout_graphql("basket", "BasketPageSaveBasket", queries.SAVE_AMEND_BASKET, {"orderChannel": ORDER_CHANNEL})
        result = data["saveAmendOrderBasket"]
        if not result.get("succeeded"):
            raise JumboCheckoutError(
                result.get("reason"),
                result.get("errorMessage"),
                spend_limit=_money(result.get("spendLimit")),
                exceeded_amount=_money(result.get("exceededAmount")),
            )

    async def discard_order_amendment(self) -> None:
        """Drop the changes to the order that is being amended; the order stays as it was."""
        await self.empty_basket(BasketType.AMEND_ORDER)

    async def get_order_checkout_session(self, order_id: int | str) -> OrderCheckoutSession | None:
        """Return the delivery slot and store of a placed order, to change them."""
        data = await self._checkout_graphql("orders", "CheckoutOrderSession", queries.ORDER_SESSION, {"orderId": int(order_id)})
        return OrderCheckoutSession.from_dict(data["checkoutOrderSession"]) if data["checkoutOrderSession"] else None

    async def get_order_delivery_periods(self, order_id: int | str) -> list[DeliveryDay]:
        """Return the delivery slots a placed order can be moved to, per day."""
        data = await self._checkout_graphql(
            "orders", "CheckoutOrderSessionDeliveryPeriods", queries.ORDER_DELIVERY_PERIODS, {"orderId": int(order_id)}
        )
        return [DeliveryDay.from_dict(day) for day in data["checkoutOrderDeliveryPeriods"] or []]

    async def set_order_store(self, order_id: int | str, store_id: str) -> OrderCheckoutSession:
        """Choose another store for a placed order; only needed when the store of the new slot differs."""
        data = await self._checkout_graphql(
            "orders", "SaveStoreToCheckoutOrderSession", queries.SAVE_ORDER_STORE, {"input": {"storeId": store_id, "orderId": int(order_id)}}
        )
        return OrderCheckoutSession.from_dict(data["saveStoreToCheckoutOrderSession"]["session"])

    async def reserve_order_delivery_period(self, order_id: int | str, start_date_time: str, end_date_time: str) -> OrderCheckoutSession:
        """Reserve another delivery slot for a placed order; `update_order` makes it final."""
        reservation = {"orderId": int(order_id), "startDateTime": start_date_time, "endDateTime": end_date_time}
        data = await self._checkout_graphql(
            "orders", "ReserveCheckoutOrderDeliveryPeriod", queries.RESERVE_ORDER_DELIVERY_PERIOD, {"input": reservation}
        )
        return OrderCheckoutSession.from_dict(data["reserveCheckoutOrderDeliveryPeriod"]["session"])

    async def update_order(self, order_id: int | str) -> str:
        """Move a placed order to the delivery slot that was reserved for it and return the order id."""
        data = await self._checkout_graphql(
            "orders", "CheckoutUpdateOrder", queries.UPDATE_ORDER, {"input": {"orderId": int(order_id), "orderChannel": ORDER_CHANNEL}}
        )
        return str(data["checkoutUpdateOrder"]["orderId"])

    async def _save_order_voucher_codes(self, order_id: int | str, operation: str, codes: list[str], order_channel: str) -> str:
        order_input = {
            "orderId": int(order_id),
            "orderChannel": order_channel,
            "updates": [{"op": operation, "path": "VOUCHER_CODES", "voucherCodes": codes}],
        }
        data = await self._checkout_graphql("orders", "OrderPagesSaveOrder", queries.SAVE_ORDER, {"input": order_input})
        return str(data["saveOrder"]["orderId"])

    async def add_order_voucher_codes(self, order_id: int | str, codes: list[str]) -> str:
        """Add voucher codes to a placed order and return the order id; Jumbo does not check here that a code is valid."""
        # The Jumbo app sends this channel when it adds a code, and its own channel when it removes one
        return await self._save_order_voucher_codes(order_id, "ADD", codes, "WEB")

    async def remove_order_voucher_codes(self, order_id: int | str, codes: list[str]) -> str:
        """Remove voucher codes from a placed order and return the order id."""
        return await self._save_order_voucher_codes(order_id, "REMOVE", codes, ORDER_CHANNEL)
