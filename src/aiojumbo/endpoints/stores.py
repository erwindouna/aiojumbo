"""Stores of the Jumbo API."""

from typing import Any

from aiojumbo.client import JumboClient
from aiojumbo.exceptions import JumboResponseError
from aiojumbo.models.stores import StoreDetail, StoreLocationType, StoreSearch
from aiojumbo.queries import stores as queries

STORE_URL_PREFIX = "https://www.jumbo.com/winkel/"


def _not_found(errors: list[dict[str, Any]]) -> bool:
    return any(nested.get("message") == "Not Found" for error in errors for nested in error.get("extensions", {}).get("errors", []))


class StoresMixin(JumboClient):
    """Find stores and their opening hours; works without a login."""

    async def get_store(self, store_id: str) -> StoreDetail | None:
        """Return a store with its opening hours, address and facilities, or None when Jumbo does not know it."""
        data = await self._graphql("store", "GetStoreById", queries.GET_STORE, {"storeId": store_id}, authenticated=False)
        return StoreDetail.from_dict(data["storeV2"]) if data["storeV2"] else None

    async def get_store_by_slug(self, slug: str) -> StoreDetail | None:
        """Return a store by the end of its page on jumbo.com ("utrecht/jumbo-utrecht-rijnkade") or by the whole URL.

        Returns None when Jumbo does not know the store.
        """
        slug = slug.removeprefix(STORE_URL_PREFIX).strip("/")
        try:
            data = await self._graphql("store", "GetStoreBySlug", queries.GET_STORE_BY_SLUG, {"slug": slug}, authenticated=False)
        except JumboResponseError as err:
            if _not_found(err.errors):
                return None
            raise
        return StoreDetail.from_dict(data["storeBySlug"]) if data["storeBySlug"] else None

    async def search_stores(
        self,
        latitude: float | str,
        longitude: float | str,
        *,
        distance: float | None = None,
        page: int = 0,
        size: int | None = None,
        location_types: list[StoreLocationType] | None = None,
    ) -> StoreSearch:
        """Return one page of stores near a location, nearest first; `distance` limits the search in kilometres.

        Without `location_types` only supermarkets are returned. Like the app, this leaves out stores that offer no way of shopping
        (Jumbo also lists old copies of stores); `total_count` and `total_pages` still count them.
        """
        optional = {"distance": distance, "size": size}
        stores_input = {
            "latitude": str(latitude),
            "longitude": str(longitude),
            "page": page,
            "locationTypes": location_types or [StoreLocationType.SUPERMARKET],
            **{key: value for key, value in optional.items() if value is not None},
        }
        data = await self._graphql("store", "GetStoreList", queries.STORE_LIST, {"input": stores_input}, authenticated=False)
        result = StoreSearch.from_dict(data["storesByCoordinates"])
        result.stores = [store for store in result.stores if store.commerce is None or store.commerce.active]
        return result
