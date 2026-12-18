"""GraphQL documents for the Jumbo product catalog."""

_PRICE_FIELDS = "price { price promoPrice pricePerUnit { price unit } }"
_QUANTITY_FIELDS = "quantityDetails { minAmount maxAmount stepAmount defaultAmount }"
_CATEGORY_FIELDS = "rootCategory categories { id name path }"
_PROMOTION_FIELDS = """promotions {
      id
      tags { text inverse }
      durationTexts { shortTitle }
      start { iso }
      end { iso }
      group
      maxPromotionQuantity
      isKiesAndMix
      image
      url
    }"""

# Product fields of a product card, as the app shows them in search results, alternatives and recipes
PRODUCT_CARD_FIELDS = f"""
    sku
    title
    brand
    ean
    subtitle: packSizeDisplay
    image
    link
    inAssortment
    rootCategory
    assortmentEligibility {{ orderable orderabilityStatus }}
    availability {{ availability isAvailable label reason }}
    {_PRICE_FIELDS}
    {_QUANTITY_FIELDS}
    {_PROMOTION_FIELDS}
"""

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
    {_CATEGORY_FIELDS}
    {_PROMOTION_FIELDS}
  }}
}}
"""

PRODUCT_ALTERNATIVES = f"""
query GetProductAlternatives($sku: String!) {{
  product(sku: $sku) {{
    alternatives {{
      {PRODUCT_CARD_FIELDS}
      categories {{ id name path }}
    }}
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
    {_CATEGORY_FIELDS}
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
    {_PROMOTION_FIELDS}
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
      {PRODUCT_CARD_FIELDS}
    }}
  }}
}}
"""
