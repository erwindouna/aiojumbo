"""GraphQL documents for the Jumbo basket."""

BASKET_FRAGMENT = """
fragment BasketFields on Basket {
  id
  type
  totalProductCount
  lines {
    id
    sku
    quantity
    details {
      sku
      title
      brand
      subtitle
      image
      link
      assortmentEligibility { orderable orderabilityStatus }
      availability { availability isAvailable label reason }
      price { price promoPrice pricePerUnit { price unit } }
      quantityDetails { minAmount maxAmount stepAmount defaultAmount }
    }
  }
  calculation(voucherCodes: $voucherCodes, shippingCosts: $shippingCosts) {
    totals {
      itemTotal { amount currency }
      totalToPay { amount currency }
      discounts { totalDiscounts { amount currency } }
      deposit { totalDeposit { amount currency } }
    }
    checkoutMinimumOrderValue(channel: $orderChannel, customerId: $customerId) {
      ... on CheckoutMinimumOrderValue {
        homeDelivery { isReached minimumOrderValue { amount currency } }
        collection { isReached minimumOrderValue { amount currency } }
      }
    }
  }
}
"""

BASKET_VARIABLES = "$voucherCodes: [String!], $shippingCosts: MoneyTypeInput, $orderChannel: OrderChannel!, $customerId: String"

BASKET_OR_ERROR = """
    ... on Basket { ...BasketFields }
    ... on Error { reason errorMessage }
"""

ACTIVE_BASKET = (
    "query ActiveBasket("
    + BASKET_VARIABLES
    + """) {
  activeBasket {
    ... on ActiveBasketResult { basket { ...BasketFields } }
    ... on BasketError { reason errorMessage }
  }
}
"""
    + BASKET_FRAGMENT
)

ADD_BASKET_LINES = (
    "mutation AddBasketItems($input: AddBasketLinesInput!, "
    + BASKET_VARIABLES
    + """) {
  addBasketLines(input: $input) {"""
    + BASKET_OR_ERROR
    + """  }
}
"""
    + BASKET_FRAGMENT
)

UPDATE_BASKET_LINE = (
    "mutation UpdateBasketItem($input: UpdateBasketLineQuantityInput!, "
    + BASKET_VARIABLES
    + """) {
  updateBasketLineQuantity(input: $input) {"""
    + BASKET_OR_ERROR
    + """  }
}
"""
    + BASKET_FRAGMENT
)

REMOVE_BASKET_LINES = (
    "mutation RemoveBasketItems($input: RemoveBasketLinesInput!, "
    + BASKET_VARIABLES
    + """) {
  removeBasketLines(input: $input) {"""
    + BASKET_OR_ERROR
    + """  }
}
"""
    + BASKET_FRAGMENT
)

SWAP_BASKET_LINE = (
    "mutation SwapBasketItem($input: SwapBasketLineInput!, "
    + BASKET_VARIABLES
    + """) {
  swapBasketLine(input: $input) {"""
    + BASKET_OR_ERROR
    + """  }
}
"""
    + BASKET_FRAGMENT
)

EMPTY_BASKET = """mutation EmptyBasket($type: BasketType!) {
  emptyBasket(type: $type) {
    ... on EmptyBasket { succeeded }
    ... on Error { reason errorMessage }
  }
}
"""
