"""Products of the Jumbo API."""

from aiojumbo.client import JumboClient
from aiojumbo.models.products import Product, SearchResult
from aiojumbo.queries import products as queries


class ProductsMixin(JumboClient):
    """Search and look up products."""

    async def search_products(self, terms: str, *, limit: int = 10) -> SearchResult:
        """Search products by keyword. A barcode (EAN) as search term finds the product that carries it."""
        data = await self._graphql(
            "search",
            "SearchProductsByKeyword",
            queries.SEARCH_PRODUCTS,
            {"input": {"searchType": "keyword", "searchTerms": terms, "limit": limit}},
            authenticated=False,
        )
        return SearchResult.from_dict(data["searchProducts"])

    async def find_product(self, terms: str) -> Product | None:
        """Return the first product for a keyword or barcode that can be ordered."""
        result = await self.search_products(terms)
        return next((product for product in result.products if product.orderable), None)
