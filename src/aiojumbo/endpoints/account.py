"""Changes to the account of the Jumbo API."""

from typing import Any

from aiojumbo.client import JumboClient
from aiojumbo.exceptions import JumboAuthenticationError, JumboResponseError
from aiojumbo.models.account import (
    CustomerAddress,
    DietaryPreferences,
    FavoriteStore,
    FoundAddress,
    NewsletterPreferences,
    PushNotificationPreferences,
)
from aiojumbo.queries import account as queries

STATUS_SUCCESS = "SUCCESS"


class AccountMixin(JumboClient):
    """Change the account of the customer."""

    def _customer_id(self) -> str:
        if self.tokens is None or self.tokens.customer_id is None:
            msg = "Not logged in"
            raise JumboAuthenticationError(msg)
        return self.tokens.customer_id

    async def _customer_update(self, operation: str, query: str, update: dict[str, Any]) -> None:
        data = await self._graphql("account", operation, query, {"input": {"id": self._customer_id(), **update}}, authenticated=True)
        result = data["customerUpdate"]
        if not result["success"]:
            msg = f"Jumbo rejected {operation}: {result.get('code')}: {(result.get('error') or {}).get('errorMessage')}"
            raise JumboResponseError(msg)

    async def update_name(self, first_name: str, last_name: str | None = None, *, middle_name: str | None = None) -> None:
        """Change the name of the customer; without a last name only the first name changes."""
        name = {"firstName": first_name, "lastName": last_name, "middleName": middle_name}
        await self._customer_update(
            "customerUpdate", queries.CUSTOMER_UPDATE, {"customer": {"name": {key: value for key, value in name.items() if value is not None}}}
        )

    async def update_phone_number(self, phone_number: str) -> None:
        """Change the phone number of the customer."""
        await self._customer_update("customerUpdate", queries.CUSTOMER_UPDATE, {"customer": {"phoneNumber": phone_number}})

    async def update_delivery_note(self, delivery_note: str) -> None:
        """Change the note for the delivery driver."""
        await self._customer_update("customerUpdate", queries.CUSTOMER_UPDATE, {"preferences": {"communication": {"deliveryNote": delivery_note}}})

    async def update_addresses(self, addresses: list[CustomerAddress], *, delivery_note: str) -> None:
        """Replace all addresses of the customer and set the note for the delivery driver.

        Jumbo stores the list as given, so pass the addresses that have to stay as well.
        """
        await self._customer_update(
            "customerUpdate",
            queries.CUSTOMER_UPDATE,
            {"preferences": {"communication": {"deliveryNote": delivery_note}}, "addresses": [address.to_input() for address in addresses]},
        )

    async def update_communication_preferences(self, newsletter: NewsletterPreferences, push: PushNotificationPreferences) -> None:
        """Change which newsletters and push notifications the customer receives."""
        # The app switches SMS off together with transactional push on, and leaves it alone otherwise
        push_notifications = push.to_dict() | ({"sms": False} if push.transactional else {})
        await self._customer_update(
            "CustomerUpdatePushNotification",
            queries.CUSTOMER_UPDATE_PUSH_NOTIFICATION,
            {"preferences": {"newsletter": newsletter.to_dict(), "pushNotifications": push_notifications}},
        )

    async def update_sms_notifications(self, *, enabled: bool) -> None:
        """Switch SMS messages about orders on or off; switching them on switches transactional push notifications off."""
        push_notifications = {"sms": enabled} | ({"transactional": False} if enabled else {})
        await self._customer_update(
            "CustomerUpdatePushNotification", queries.CUSTOMER_UPDATE_PUSH_NOTIFICATION, {"preferences": {"pushNotifications": push_notifications}}
        )

    async def set_favorite_store(self, store_id: str) -> FavoriteStore:
        """Make a store the favourite store of the customer and return the stored favourite store."""
        customer_id = self._customer_id()
        store = (await self._graphql("account", "getComplexNumber", queries.STORE_COMPLEX_NUMBER, {"storeId": store_id}, authenticated=True))[
            "storeV2"
        ]
        if not store:
            msg = f"Jumbo does not know store {store_id}"
            raise JumboResponseError(msg)
        complex_number = store["complexNumber"]
        customer = {
            "preference": {
                "store": {
                    "acquiringStore": {"sapId": store_id, "complexNumber": complex_number},
                    "homeStore": {"city": store["location"]["address"]["city"], "name": store["name"], "complexNumber": complex_number},
                }
            }
        }
        data = await self._graphql(
            "account",
            "updateCustomerFavoriteStoreMutation",
            queries.UPDATE_FAVORITE_STORE,
            {"customerId": customer_id, "customer": customer},
            authenticated=True,
        )
        result = data["updateCustomer"]
        if result["status"] != STATUS_SUCCESS:
            msg = f"Jumbo rejected updateCustomerFavoriteStoreMutation: {result['status']}"
            raise JumboResponseError(msg)
        return FavoriteStore.from_dict(result["customer"]["preference"]["store"]["homeStore"])

    async def update_email(self, current_email: str, new_email: str, password: str) -> None:
        """Ask Jumbo to change the email address of the login; Jumbo then mails a link to confirm the new address."""
        variables = {"customerId": self._customer_id(), "currentEmail": current_email, "newEmail": new_email, "password": password}
        data = await self._graphql("account", "updateCustomerEmail", queries.UPDATE_EMAIL, variables, authenticated=True)
        result = data["updateUsername"]
        if result["status"] != STATUS_SUCCESS:
            msg = f"Jumbo rejected updateCustomerEmail: {result['status']}"
            raise JumboResponseError(msg)

    async def get_dietary_preferences(self) -> DietaryPreferences:
        """Return the allergens the customer wants to be warned about."""
        data = await self._graphql(
            "account", "fetchDietaryPreference", queries.DIETARY_PREFERENCES, {"customerId": self._customer_id()}, authenticated=True
        )
        if not data["cdmCustomer"]:
            msg = "Jumbo returned no customer"
            raise JumboResponseError(msg)
        return DietaryPreferences.from_dict((data["cdmCustomer"]["preference"] or {}).get("dietary") or {})

    async def update_dietary_preferences(self, preferences: DietaryPreferences) -> None:
        """Change the allergens the customer wants to be warned about; flags that are None are left out."""
        await self._graphql(
            "account",
            "updateDietaryPreferences",
            queries.UPDATE_DIETARY_PREFERENCES,
            {"customerId": self._customer_id(), **preferences.to_variables()},
            authenticated=True,
        )

    async def search_address(self, postal_code: str, house_number: int) -> list[FoundAddress]:
        """Return the addresses Jumbo knows for a postal code and house number; works without a login."""
        data = await self._graphql(
            "account",
            "AddressSearch",
            queries.ADDRESS_SEARCH,
            {"input": {"postalCode": postal_code, "houseNumber": house_number}},
            authenticated=False,
        )
        return [FoundAddress.from_dict(address) for address in (data["addressSearch"] or {}).get("addresses") or []]
