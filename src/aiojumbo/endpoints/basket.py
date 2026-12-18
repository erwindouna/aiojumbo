"""Basket of the Jumbo API."""

from typing import TYPE_CHECKING, Any

from aiojumbo.client import JumboClient
from aiojumbo.const import ORDER_CHANNEL
from aiojumbo.exceptions import JumboBasketError
from aiojumbo.models.basket import Basket, BasketType, NewBasketLine
from aiojumbo.queries import basket as queries

if TYPE_CHECKING:
    from collections.abc import Sequence

    from aiojumbo.models.common import Money


class BasketMixin(JumboClient):
    """Read and change the basket."""

    def _basket_variables(self, shipping_costs: Money | None = None, voucher_codes: list[str] | None = None) -> dict[str, Any]:
        return {
            "orderChannel": ORDER_CHANNEL,
            "customerId": self.tokens.customer_id if self.tokens else None,
            "shippingCosts": {"amount": str(shipping_costs.amount), "currency": shipping_costs.currency} if shipping_costs else None,
            "voucherCodes": voucher_codes or [],
        }

    async def _basket_mutation(self, operation: str, query: str, field: str, mutation_input: dict[str, Any]) -> Basket:
        data = await self._graphql("basket", operation, query, {"input": mutation_input, **self._basket_variables()}, authenticated=True)
        result = data[field]
        if "id" not in result:
            raise JumboBasketError(result.get("reason"), result.get("errorMessage"))
        return Basket.from_dict(result)

    async def get_basket(self, *, shipping_costs: Money | None = None, voucher_codes: list[str] | None = None) -> Basket:
        """Return the active basket, calculated with the costs of the reserved delivery slot and the voucher codes of the checkout."""
        variables = self._basket_variables(shipping_costs, voucher_codes)
        data = await self._graphql("basket", "ActiveBasket", queries.ACTIVE_BASKET, variables, authenticated=True)
        result = data["activeBasket"]
        if "basket" not in result:
            raise JumboBasketError(result.get("reason"), result.get("errorMessage"))
        return Basket.from_dict(result["basket"])

    async def add_to_basket(self, sku: str, quantity: int = 1, *, basket_type: BasketType = BasketType.ECOMMERCE) -> Basket:
        """Add a product to the basket as a new line and return the basket.

        Use `set_basket_quantity` for a product that may already be in the basket.
        """
        return await self.add_basket_lines([NewBasketLine(sku=sku, quantity=quantity)], basket_type=basket_type)

    async def add_basket_lines(self, lines: Sequence[NewBasketLine], *, basket_type: BasketType = BasketType.ECOMMERCE) -> Basket:
        """Add products to the basket as new lines in one request and return the basket.

        This is how the Jumbo app adds all products of a recipe at once.
        """
        if not lines:
            msg = "Pass at least one line"
            raise ValueError(msg)
        return await self._basket_mutation(
            "AddBasketItems",
            queries.ADD_BASKET_LINES,
            "addBasketLines",
            {"lines": [{"sku": line.sku, "quantity": line.quantity} for line in lines], "type": basket_type},
        )

    async def update_basket_line(self, line_id: str, quantity: int, *, basket_type: BasketType = BasketType.ECOMMERCE) -> Basket:
        """Set the quantity of a basket line and return the basket."""
        return await self._basket_mutation(
            "UpdateBasketItem", queries.UPDATE_BASKET_LINE, "updateBasketLineQuantity", {"id": line_id, "quantity": quantity, "type": basket_type}
        )

    async def remove_basket_lines(self, line_ids: list[str], *, basket_type: BasketType = BasketType.ECOMMERCE) -> Basket:
        """Remove lines from the basket and return the basket."""
        return await self._basket_mutation(
            "RemoveBasketItems", queries.REMOVE_BASKET_LINES, "removeBasketLines", {"ids": line_ids, "type": basket_type}
        )

    async def swap_basket_line(self, line_id: str, sku: str, quantity: int = 1, *, basket_type: BasketType = BasketType.ECOMMERCE) -> Basket:
        """Replace the product of a basket line by another product, such as an alternative, and return the basket."""
        return await self._basket_mutation(
            "SwapBasketItem",
            queries.SWAP_BASKET_LINE,
            "swapBasketLine",
            {"lineId": line_id, "newItem": {"sku": sku, "quantity": quantity}, "type": basket_type},
        )

    async def empty_basket(self, basket_type: BasketType = BasketType.ECOMMERCE) -> None:
        """Remove everything from the basket; for the basket of an order that is being changed this drops the changes."""
        data = await self._graphql("basket", "EmptyBasket", queries.EMPTY_BASKET, {"type": basket_type}, authenticated=True)
        result = data["emptyBasket"]
        if not result.get("succeeded"):
            raise JumboBasketError(result.get("reason"), result.get("errorMessage"))

    async def set_basket_quantity(self, sku: str, quantity: int) -> Basket:
        """Set how many of a product are in the basket, the way the Jumbo app does, and return the basket.

        Adds the product, changes the quantity of its line, or removes the line when the quantity is 0.
        """
        basket = await self.get_basket()
        line = basket.line_for_sku(sku)
        if line is None:
            return basket if quantity == 0 else await self.add_to_basket(sku, quantity)
        if quantity == 0:
            return await self.remove_basket_lines([line.id])
        return await self.update_basket_line(line.id, quantity)
