"""Product lists and the in-store shopping list of the Jumbo API."""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from aiojumbo.client import JumboClient
from aiojumbo.exceptions import JumboResponseError
from aiojumbo.models.catalog import ProductSearch
from aiojumbo.models.lists import CustomerProductLists, EarlierBoughtProducts, ProductList, ProductListSort, ShoppingList, ShoppingListItem
from aiojumbo.models.products import Product
from aiojumbo.queries import lists as queries

if TYPE_CHECKING:
    from collections.abc import Sequence

EARLIER_BOUGHT_LIST_ID = "mostorearlierbought"
PRODUCT_LIST_TITLE_MAX_LENGTH = 200
SHOPPING_LIST_TERM_MAX_LENGTH = 90


def _reference_date() -> str:
    """Return the current time the way the Jumbo app sends it: UTC, rounded down to the minute."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:00.000Z")


def _check_term(term: str | None) -> None:
    if term is not None and len(term) > SHOPPING_LIST_TERM_MAX_LENGTH:
        msg = f"A shopping list term can be at most {SHOPPING_LIST_TERM_MAX_LENGTH} characters"
        raise ValueError(msg)


class ListsMixin(JumboClient):
    """Read and change product lists and the in-store shopping list."""

    async def _product_list_v2(self, operation: str, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        data = await self._graphql("list", operation, query, variables, authenticated=True)
        result: dict[str, Any] | None = data["productListV2"]
        if result is None:
            msg = f"Jumbo answered {operation} without a product list"
            raise JumboResponseError(msg)
        return result

    async def _shopping_list(self, operation: str, query: str, field: str, expected: str, variables: dict[str, Any]) -> dict[str, Any]:
        data = await self._graphql("list", operation, query, variables, authenticated=True)
        result: dict[str, Any] = data[field]
        if expected not in result:
            msg = f"Jumbo rejected {operation}: {result.get('reason')}: {result.get('errorMessage')}"
            raise JumboResponseError(msg)
        return result

    async def _edit_shopping_list_item(self, item: dict[str, Any]) -> list[ShoppingListItem]:
        result = await self._shopping_list(
            "EditShoppingListItems", queries.EDIT_SHOPPING_LIST_ITEMS, "editShoppingListItems", "items", {"input": {"items": [item]}}
        )
        return [ShoppingListItem.from_dict(entry) for entry in result["items"]]

    async def get_product_lists(self, *, offset: int = 0, limit: int = 25) -> CustomerProductLists:
        """Return the customer's own product lists and the favourites list, each with its first four items."""
        data = await self._graphql(
            "list",
            "GetCustomerProductLists",
            queries.GET_CUSTOMER_PRODUCT_LISTS,
            {"listPagination": {"offset": offset, "limit": limit}, "listItemPagination": {"offset": 0, "limit": 4}},
            authenticated=True,
        )
        return CustomerProductLists.from_dict(data)

    async def get_product_list(self, list_id: str, *, sort: ProductListSort | None = None, offset: int = 0, limit: int = 25) -> ProductList:
        """Return a product list with one page of its items."""
        variables: dict[str, Any] = {
            "listId": list_id,
            "listItemsPagination": {"offset": offset, "limit": limit},
            "referenceDate": _reference_date(),
        }
        if sort is not None:
            variables["sort"] = sort
        return ProductList.from_dict(await self._product_list_v2("GetProductList", queries.GET_PRODUCT_LIST, variables))

    async def get_earlier_bought_products(
        self, *, sort: ProductListSort = ProductListSort.TIMES_BOUGHT, offset: int = 0, limit: int = 24
    ) -> EarlierBoughtProducts:
        """Return one page of the products the customer bought before."""
        result = await self._product_list_v2(
            "productListV2Query",
            queries.EARLIER_BOUGHT_PRODUCTS,
            {"productListV2Id": EARLIER_BOUGHT_LIST_ID, "sort": sort, "pagination": {"limit": limit, "offset": offset}},
        )
        return EarlierBoughtProducts(
            products_count=result.get("productsCount"),
            sort_options=result.get("sortOptions"),
            products=[Product.from_dict(item["product"]) for item in result.get("items") or [] if item.get("product")],
        )

    async def get_product_list_skus(self, list_id: str) -> list[str]:
        """Return the SKUs of all products on a product list, without paging."""
        result = await self._product_list_v2("GetProductListSkus", queries.PRODUCT_LIST_SKUS, {"productListV2Id": list_id})
        skus: list[str] = result.get("skus") or []
        return skus

    async def get_earlier_bought_skus(self) -> list[str]:
        """Return the SKUs of all products the customer bought before."""
        return await self.get_product_list_skus(EARLIER_BOUGHT_LIST_ID)

    async def search_earlier_bought_products(
        self, terms: str, *, skus: Sequence[str] | None = None, offset: int = 0, limit: int | None = None
    ) -> ProductSearch:
        """Search the products the customer bought before, one page at a time, the way the Jumbo app searches its "bought before" page.

        Pass `skus` from `get_earlier_bought_skus` to skip fetching them again for every search.
        """
        if skus is None:
            skus = await self.get_earlier_bought_skus()
        if not skus:
            return ProductSearch(count=0)
        search_input: dict[str, Any] = {"offSet": offset, "searchType": "keyword", "searchTerms": terms, "skuFilter": ",".join(skus)}
        if limit is not None:
            search_input["limit"] = limit
        data = await self._graphql(
            "list", "GetEarlierBoughtListSearchResult", queries.SEARCH_EARLIER_BOUGHT, {"input": search_input}, authenticated=True
        )
        return ProductSearch.from_dict(data["searchProducts"])

    async def create_product_list(self, title: str) -> str:
        """Create a product list and return its id."""
        if len(title) > PRODUCT_LIST_TITLE_MAX_LENGTH:
            msg = f"A product list title can be at most {PRODUCT_LIST_TITLE_MAX_LENGTH} characters"
            raise ValueError(msg)
        data = await self._graphql("list", "CreateProductList", queries.CREATE_PRODUCT_LIST, {"input": {"title": title}}, authenticated=True)
        list_id: str = data["createProductList"]["id"]
        return list_id

    async def delete_product_list(self, list_id: str) -> None:
        """Delete a product list."""
        await self._graphql("list", "DeleteProductList", queries.DELETE_PRODUCT_LIST, {"listId": list_id}, authenticated=True)

    async def add_product_list_item(self, list_id: str, sku: str, quantity: float = 1) -> ProductList:
        """Add a product to a product list and return the list."""
        data = await self._graphql(
            "list",
            "AddProductListItem",
            queries.ADD_PRODUCT_LIST_ITEM,
            {
                "listId": list_id,
                "referenceDate": _reference_date(),
                "input": {"product": {"id": sku}, "quantity": {"amount": quantity, "unit": "pieces"}},
            },
            authenticated=True,
        )
        return ProductList.from_dict(data["addProductListItem"])

    async def remove_product_list_item(self, list_id: str, sku: str) -> ProductList:
        """Remove a product from a product list and return the list, without its items."""
        data = await self._graphql(
            "list", "DeleteProductListItemBySku", queries.DELETE_PRODUCT_LIST_ITEM_BY_SKU, {"listId": list_id, "sku": sku}, authenticated=True
        )
        return ProductList.from_dict(data["deleteProductListItemBySku"])

    async def get_shopping_list(self) -> ShoppingList:
        """Return the in-store shopping list."""
        return ShoppingList.from_dict(await self._shopping_list("ShoppingList", queries.SHOPPING_LIST, "shoppingList", "items", {}))

    async def add_shopping_list_item(self, *, term: str | None = None, sku: str | None = None) -> list[ShoppingListItem]:
        """Add a free text item or a product to the in-store shopping list and return the items Jumbo answers with."""
        if (term is None) == (sku is None):
            msg = "Pass either a term or a sku"
            raise ValueError(msg)
        _check_term(term)
        return await self._edit_shopping_list_item({"term": term, "completed": False} if sku is None else {"sku": sku, "completed": False})

    async def update_shopping_list_item(
        self, item_id: str, *, completed: bool, term: str | None = None, sku: str | None = None
    ) -> list[ShoppingListItem]:
        """Replace an item of the in-store shopping list; pass its current term or sku along to only check or uncheck it."""
        _check_term(term)
        return await self._edit_shopping_list_item({"id": item_id, "term": term, "sku": sku, "completed": completed})

    async def remove_shopping_list_items(self, item_ids: list[str]) -> list[str]:
        """Remove items from the in-store shopping list and return the removed ids; basket lines stay as they are."""
        result = await self._shopping_list(
            "RemoveShoppingListItems",
            queries.REMOVE_SHOPPING_LIST_ITEMS,
            "removeShoppingListItems",
            "itemIds",
            {"input": {"shoppingListItemIds": item_ids}},
        )
        item_ids_removed: list[str] = result["itemIds"]
        return item_ids_removed

    async def toggle_shopping_list(self, *, active: bool) -> bool:
        """Switch between the in-store list mode (True) and online ordering (False); return the new state."""
        result = await self._shopping_list(
            "toggleShoppingList", queries.TOGGLE_SHOPPING_LIST, "toggleShoppingList", "isActive", {"input": {"active": active}}
        )
        is_active: bool = result["isActive"]
        return is_active
