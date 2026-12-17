"""Customer of the Jumbo API."""

from aiojumbo.client import JumboClient
from aiojumbo.exceptions import JumboAuthenticationError, JumboResponseError
from aiojumbo.models.customer import Customer, CustomerPromotion, Profile
from aiojumbo.queries import customer as queries


class CustomerMixin(JumboClient):
    """Read the customer, the loyalty profile and the personal promotions."""

    async def get_customer(self) -> Customer:
        """Return the name, email address and favourite store of the customer."""
        if self.tokens is None:
            msg = "Not logged in"
            raise JumboAuthenticationError(msg)
        data = await self._graphql(
            "account", "CustomerDetails", queries.CUSTOMER_DETAILS, {"customerId": self.tokens.customer_id}, authenticated=True
        )
        if not data["customer"]:
            msg = "Jumbo returned no customer"
            raise JumboResponseError(msg)
        return Customer.from_dict(data["customer"])

    async def get_profile(self) -> Profile:
        """Return the loyalty profile of the customer, with the loyalty card number."""
        data = await self._graphql("account", "GetProfile", queries.GET_PROFILE, {}, authenticated=True)
        if not data["getProfile"]:
            msg = "Jumbo returned no profile"
            raise JumboResponseError(msg)
        return Profile.from_dict(data["getProfile"])

    async def get_promotions(self) -> list[CustomerPromotion]:
        """Return the personal promotions of the customer."""
        data = await self._graphql("promotion", "GetCustomerPromotions", queries.GET_CUSTOMER_PROMOTIONS, {}, authenticated=True)
        return [CustomerPromotion.from_dict(promotion) for promotion in data["getCustomerPromotions"] or []]
