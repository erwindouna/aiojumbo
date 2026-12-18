"""Product catalog of the Jumbo API."""

from aiojumbo.client import JumboClient
from aiojumbo.models.catalog import ProductDetail, ProductSearch, ProductSort, SearchSuggestions, SearchType
from aiojumbo.models.products import Product
from aiojumbo.queries import catalog as queries

MISSING_PRODUCT_TITLE = "__MISSING__PRODUCT__"


class CatalogMixin(JumboClient):
    """Look up and search products."""

    async def get_products(self, skus: list[str]) -> list[Product]:
        """Return the products with these SKUs; unknown SKUs are left out."""
        data = await self._graphql("product", "Products", queries.PRODUCTS, {"skus": skus}, authenticated=False)
        return [Product.from_dict(product) for product in data["products"] if product["title"] != MISSING_PRODUCT_TITLE]

    async def get_product(self, sku: str) -> ProductDetail | None:
        """Return the details of a product, including its barcode (EAN), or None when it does not exist."""
        data = await self._graphql("product", "productDetail", queries.PRODUCT_DETAIL, {"sku": sku}, authenticated=False)
        return ProductDetail.from_dict(data["product"]) if data["product"] else None

    async def get_product_alternatives(self, sku: str) -> list[Product]:
        """Return the products Jumbo suggests instead of a product, for example when it is not available.

        Returns an empty list for an unknown SKU.
        """
        data = await self._graphql("product", "GetProductAlternatives", queries.PRODUCT_ALTERNATIVES, {"sku": sku}, authenticated=False)
        if data["product"] is None:
            return []
        return [Product.from_dict(product) for product in data["product"]["alternatives"] or []]

    async def get_search_suggestions(self, terms: str) -> SearchSuggestions:
        """Return suggested search terms and brands for the start of a search term."""
        data = await self._graphql(
            "search",
            "SearchSuggestions",
            queries.SEARCH_SUGGESTIONS,
            {"input": {"searchTerms": terms, "bloomreachCookieId": "", "currentUrl": "", "previousUrl": ""}},
            authenticated=False,
        )
        return SearchSuggestions.from_dict(data["searchSuggestions"])

    async def search(
        self,
        terms: str,
        *,
        search_type: SearchType = SearchType.KEYWORD,
        offset: int = 0,
        limit: int | None = None,
        sort: ProductSort | None = None,
        friendly_url: str | None = None,
    ) -> ProductSearch:
        """Search products, one page at a time.

        Page with `offset`; `count` of the result is the total. To filter, pass the `friendly_url` of a facet value of an earlier result.
        """
        optional = {"limit": limit, "sort": sort, "friendlyUrl": friendly_url}
        search_input = {
            "searchType": search_type,
            "searchTerms": terms,
            "offSet": offset,
            **{key: value for key, value in optional.items() if value is not None},
        }
        data = await self._graphql("search", "SearchProducts", queries.SEARCH_PRODUCTS, {"input": search_input}, authenticated=False)
        return ProductSearch.from_dict(data["searchProducts"])

    async def get_product_by_barcode(self, barcode: str) -> Product | None:
        """Return the product with a barcode (EAN-13, EAN-8, UPC-A or GTIN-14), or None when Jumbo does not sell it.

        Like the scanner of the app this searches with the barcode as keyword, which only finds exact barcodes. The product may not be
        orderable; check `orderable` before adding it to the basket.
        """
        ean = "".join(barcode.split())
        if not ean.isdigit():
            msg = f"Not a barcode: {barcode}"
            raise ValueError(msg)
        # Jumbo knows EAN-13 and EAN-8; UPC-A is an EAN-13 with a leading zero and GTIN-14 adds one more
        if len(ean) == 12:
            ean = f"0{ean}"
        elif len(ean) == 14 and ean.startswith("0"):
            ean = ean[1:]
        products = (await self.search(ean)).products
        return next((product for product in products if product.ean == ean), products[0] if products else None)

    async def find_product(self, terms: str) -> Product | None:
        """Return the first product for a keyword that can be ordered; use `get_product_by_barcode` for a barcode."""
        result = await self.search(terms)
        return next((product for product in result.products if product.orderable), None)
