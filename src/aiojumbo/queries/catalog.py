"""GraphQL documents for the Jumbo product catalog."""

_PRICE_FIELDS = "price { price promoPrice pricePerUnit { price unit } }"
_QUANTITY_FIELDS = "quantityDetails { minAmount maxAmount stepAmount defaultAmount }"

PRODUCTS = f"""
query Products($skus: [String!]!) {{
  products(skus: $skus) {{
    sku
    title
    subtitle
    image
    link
    assortmentEligibility {{ orderable }}
    availability {{ availability isAvailable reason }}
    {_PRICE_FIELDS}
    {_QUANTITY_FIELDS}
  }}
}}
"""

PRODUCT_DETAIL = f"""
query productDetail($sku: String!) {{
  product(sku: $sku) {{
    sku
    title
    brand
    subtitle
    image
    link
    ean
    rootCategory
    categories {{ id name path }}
    canonicalUrl
    description
    ingredients
    productAllergens {{ contains mayContain }}
    nutriScore {{ value }}
    storage
    preparationAndUsage
    origin
    alcoholByVolume
    regulatedProductName
    safetyWarning
    isMedicine
    assortmentEligibility {{ orderable orderabilityStatus }}
    availability {{ availability isAvailable label reason }}
    {_PRICE_FIELDS}
    {_QUANTITY_FIELDS}
  }}
}}
"""

SEARCH_SUGGESTIONS = """
query SearchSuggestions($input: SearchSuggestionsInput) {
  searchSuggestions(input: $input) {
    keywords { query displayText }
    brands { query displayText link }
  }
}
"""

SEARCH_PRODUCTS = f"""
query SearchProducts($input: ProductSearchInput!) {{
  searchProducts(input: $input) {{
    start
    count
    sortOptions {{ text friendlyUrl selected }}
    facets {{
      key
      displayName
      multiSelect
      values {{ id name count friendlyUrl selected }}
    }}
    products {{
      sku
      title
      brand
      subtitle: packSizeDisplay
      image
      link
      inAssortment
      assortmentEligibility {{ orderable orderabilityStatus }}
      availability {{ availability isAvailable label reason }}
      {_PRICE_FIELDS}
      {_QUANTITY_FIELDS}
    }}
  }}
}}
"""
