"""GraphQL documents for Jumbo products."""

_PRODUCT_FIELDS = """
  sku
  title
  brand
  subtitle: packSizeDisplay
  image
  link
  inAssortment
  assortmentEligibility { orderable orderabilityStatus }
  availability { availability isAvailable label reason }
  price { price promoPrice pricePerUnit { price unit } }
  quantityDetails { minAmount maxAmount stepAmount defaultAmount }
"""

SEARCH_PRODUCTS = (
    """
query SearchProductsByKeyword($input: ProductSearchInput!) {
  searchProducts(input: $input) {
    count
    products {"""
    + _PRODUCT_FIELDS
    + """    }
  }
}
"""
)
