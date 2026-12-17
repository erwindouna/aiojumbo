"""GraphQL documents for Jumbo product lists and the in-store shopping list."""

_PRODUCT_LIST_FRAGMENT = """
fragment ProductList on ProductList {
  id
  type
  title
  description
  userID
  author { name }
  items(pagination: $listItemsPagination) {
    id
    sku
    orderIndex
    product {
      sku
      title
      brand
      subtitle: packSizeDisplay
      image
      link
      assortmentEligibility { orderable orderabilityStatus }
      availability { availability isAvailable label reason }
      price(referenceDate: $referenceDate) { price promoPrice pricePerUnit { price unit } }
      quantityDetails { minAmount maxAmount stepAmount defaultAmount }
    }
    quantity { amount unit }
  }
  labels
  isFollowedByMe
  followersCount
  isPublic
  hasReachedProductLimit
  productsCount
}
"""

_SHOPPING_LIST_ITEM_FRAGMENT = """
fragment ShoppingListItem on ShoppingListItem {
  completed
  id
  term
  sku
}
"""

_SHOPPING_LIST_ERROR = "... on ShoppingListError { reason errorMessage }"

GET_CUSTOMER_PRODUCT_LISTS = """
query GetCustomerProductLists($listPagination: PaginationInput, $listItemPagination: PaginationInput) {
  customerLists: productLists(query: {type: CUSTOMER}, pagination: $listPagination) { ...CustomerProductLists }
  favouriteLists: productLists(query: {type: FAVORITE}) { ...CustomerProductLists }
  followingLists { total }
}

fragment CustomerProductLists on ProductListsResponse {
  items {
    id
    productsCount
    title
    type
    userID
    followersCount
    description
    author { name }
    items(pagination: $listItemPagination) {
      product { sku title image }
    }
  }
  total
}
"""

GET_PRODUCT_LIST = (
    """
query GetProductList($listId: ID!, $sort: String, $listItemsPagination: PaginationInput, $referenceDate: String!) {
  productListV2(id: $listId, sort: $sort) {
    ...ProductList
    sortOptions
  }
}
"""
    + _PRODUCT_LIST_FRAGMENT
)

EARLIER_BOUGHT_PRODUCTS = """
query productListV2Query($productListV2Id: ID!, $pagination: PaginationInput, $sort: String) {
  productListV2(id: $productListV2Id, sort: $sort) {
    productsCount
    sortOptions
    items(pagination: $pagination) {
      product {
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
      }
    }
  }
}
"""

PRODUCT_LIST_SKUS = """
query GetProductListSkus($productListV2Id: ID!) {
  productListV2(id: $productListV2Id) {
    skus
  }
}
"""

SEARCH_EARLIER_BOUGHT = """
query GetEarlierBoughtListSearchResult($input: ProductSearchInput!) {
  searchProducts(input: $input) {
    count
    products {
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
    }
  }
}
"""

CREATE_PRODUCT_LIST = """
mutation CreateProductList($input: CreateProductListInput!) {
  createProductList(input: $input) { id }
}
"""

DELETE_PRODUCT_LIST = """
mutation DeleteProductList($listId: String!) {
  deleteProductList(listId: $listId)
}
"""

ADD_PRODUCT_LIST_ITEM = (
    """
mutation AddProductListItem(
  $listId: String!, $input: AddProductListItemInput!, $listItemsPagination: PaginationInput, $referenceDate: String!
) {
  addProductListItem(listId: $listId, input: $input) { ...ProductList }
}
"""
    + _PRODUCT_LIST_FRAGMENT
)

DELETE_PRODUCT_LIST_ITEM_BY_SKU = """
mutation DeleteProductListItemBySku($listId: String!, $sku: String!) {
  deleteProductListItemBySku(listId: $listId, sku: $sku) {
    id
    productsCount
    title
    type
  }
}
"""

SHOPPING_LIST = (
    """
query ShoppingList {
  shoppingList {
    ... on ShoppingList {
      items { ...ShoppingListItem }
      isActive
    }
    """
    + _SHOPPING_LIST_ERROR
    + """
  }
}
"""
    + _SHOPPING_LIST_ITEM_FRAGMENT
)

EDIT_SHOPPING_LIST_ITEMS = (
    """
mutation EditShoppingListItems($input: EditShoppingListItemsInput!) {
  editShoppingListItems(input: $input) {
    ... on EditShoppingListItemsResult {
      items { ...ShoppingListItem }
    }
    """
    + _SHOPPING_LIST_ERROR
    + """
  }
}
"""
    + _SHOPPING_LIST_ITEM_FRAGMENT
)

REMOVE_SHOPPING_LIST_ITEMS = (
    """
mutation RemoveShoppingListItems($input: RemoveShoppingListItemsInput!) {
  removeShoppingListItems(input: $input) {
    ... on ShoppingListItemIdsResult { itemIds }
    """
    + _SHOPPING_LIST_ERROR
    + """
  }
}
"""
)

TOGGLE_SHOPPING_LIST = (
    """
mutation toggleShoppingList($input: ToggleShoppingListInput!) {
  toggleShoppingList(input: $input) {
    ... on ShoppingListState { isActive }
    """
    + _SHOPPING_LIST_ERROR
    + """
  }
}
"""
)
