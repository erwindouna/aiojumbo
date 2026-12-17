"""GraphQL documents for the Jumbo basket."""

_BASKET_FRAGMENT = """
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

_BASKET_VARIABLES = "$voucherCodes: [String!], $shippingCosts: MoneyTypeInput, $orderChannel: OrderChannel!, $customerId: String"

_BASKET_OR_ERROR = """
    ... on Basket { ...BasketFields }
    ... on Error { reason errorMessage }
"""

ACTIVE_BASKET = (
    "query ActiveBasket("
    + _BASKET_VARIABLES
    + """) {
  activeBasket {
    ... on ActiveBasketResult { basket { ...BasketFields } }
    ... on BasketError { reason errorMessage }
  }
}
"""
    + _BASKET_FRAGMENT
)

ADD_BASKET_LINES = (
    "mutation AddBasketItems($input: AddBasketLinesInput!, "
    + _BASKET_VARIABLES
    + """) {
  addBasketLines(input: $input) {"""
    + _BASKET_OR_ERROR
    + """  }
}
"""
    + _BASKET_FRAGMENT
)

UPDATE_BASKET_LINE = (
    "mutation UpdateBasketItem($input: UpdateBasketLineQuantityInput!, "
    + _BASKET_VARIABLES
    + """) {
  updateBasketLineQuantity(input: $input) {"""
    + _BASKET_OR_ERROR
    + """  }
}
"""
    + _BASKET_FRAGMENT
)

REMOVE_BASKET_LINES = (
    "mutation RemoveBasketItems($input: RemoveBasketLinesInput!, "
    + _BASKET_VARIABLES
    + """) {
  removeBasketLines(input: $input) {"""
    + _BASKET_OR_ERROR
    + """  }
}
"""
    + _BASKET_FRAGMENT
)
