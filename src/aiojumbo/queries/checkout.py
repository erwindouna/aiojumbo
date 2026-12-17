"""GraphQL documents for the Jumbo checkout and for changing placed orders."""

from aiojumbo.queries.basket import BASKET_FRAGMENT, BASKET_OR_ERROR, BASKET_VARIABLES

_STORE_FRAGMENT = """
fragment Store on StoreV2 {
  storeId
  name
  location { address { houseNumber postalCode street city } }
}
"""

_DELIVERY_PERIOD_FRAGMENT = """
fragment ReservedDeliveryPeriod on ReservedDeliveryPeriod {
  reservationId
  deliveryPeriodId
  startDateTime
  endDateTime
  cutoffDateTime
  expirationDateTime
  priceExDiscount { amount currency }
  priceIncDiscount { amount currency }
  shippingCosts { amount currency }
}
"""

_SESSION_FRAGMENT = (
    """
fragment CheckoutSession on CheckoutSession {
  customerId
  deliveryAddress { street postalCode houseNumber addition city }
  fulfilmentType
  deliveryPeriod { ...ReservedDeliveryPeriod }
  homeDeliveryStoreV2 { ...Store }
  collectionStoreV2 { ...Store }
  voucherCodes
}
"""
    + _DELIVERY_PERIOD_FRAGMENT
    + _STORE_FRAGMENT
)

_ORDER_SESSION_FRAGMENT = (
    """
fragment CheckoutOrderSession on CheckoutOrderSession {
  collectionStoreV2 { ...Store }
  homeDeliveryStoreV2 { ...Store }
  deliveryPeriod { ...ReservedDeliveryPeriod }
}
"""
    + _DELIVERY_PERIOD_FRAGMENT
    + _STORE_FRAGMENT
)

RETRIEVE_SESSION = (
    """mutation CheckoutRetrieveSession($input: CheckoutCreateSessionInput) {
  createCheckoutSession(input: $input) {
    session { ...CheckoutSession }
  }
}
"""
    + _SESSION_FRAGMENT
)

SAVE_ADDRESS = """mutation CheckoutSaveAddress($input: SaveAddressToCheckoutSessionInput!) {
  saveAddressToCheckoutSession(input: $input) {
    address { addition city houseNumber postalCode street }
  }
}
"""

CHECK_POSTAL_CODE = """query CheckoutCheckPostalCode($postalCode: String!) {
  checkPostalCode(postalCode: $postalCode) {
    homeDeliveryAvailable
  }
}
"""

SAVE_FULFILMENT_TYPE = """mutation CheckoutSaveFulfilmentType($input: SaveFulfilmentTypeToCheckoutSessionInput!) {
  saveFulfilmentTypeToCheckoutSession(input: $input) {
    fulfilmentType
  }
}
"""

STORES = """query CheckoutStores($input: CheckoutStoresInput!) {
  checkoutStores(input: $input) {
    sapStoreID
    addressName
    distance
    address { street houseNumber city addition postalCode }
  }
}
"""

PICKUP_STORES = (
    """query StoresByCoordinates($input: StoresByCoordinatesInput!) {
  storesByCoordinates(input: $input) {
    stores {
      distance
      ...Store
    }
  }
}
"""
    + _STORE_FRAGMENT
)

SET_STORE = (
    """mutation CheckoutSetStore($input: SaveStoreToCheckoutSessionInput!) {
  saveStoreToCheckoutSession(input: $input) {
    session { ...CheckoutSession }
  }
}
"""
    + _SESSION_FRAGMENT
)

RESERVE_DELIVERY_PERIOD = (
    """mutation ReserveCheckoutDeliveryPeriod($input: ReserveCheckoutDeliveryPeriodInput!) {
  reserveCheckoutDeliveryPeriod(input: $input) {
    session { ...CheckoutSession }
  }
}
"""
    + _SESSION_FRAGMENT
)

SET_PRERESERVED_DELIVERY_PERIOD = (
    """mutation CheckoutSetPrereservedDeliveryPeriod($input: SetCheckoutPrereservedDeliveryPeriodInput!) {
  setCheckoutPrereservedDeliveryPeriod(input: $input) {
    session { ...CheckoutSession }
  }
}
"""
    + _SESSION_FRAGMENT
)

SAVE_VOUCHER_CODES = """mutation CheckoutSaveVoucherCodes($input: SaveVoucherCodesToCheckoutSessionInput!) {
  saveVoucherCodesToCheckoutSession(input: $input) {
    voucherCodes
  }
}
"""

REMOVE_VOUCHER_CODES = """mutation CheckoutRemoveVoucherCodes($input: RemoveVoucherCodesFromCheckoutSessionInput!) {
  removeVoucherCodesFromCheckoutSession(input: $input) {
    voucherCodes
  }
}
"""

DELETE_SESSION = """mutation DeleteCheckoutSession {
  deleteCheckoutSession {
    deleted
  }
}
"""

PLACE_ORDER = (
    """mutation PlaceOrder($input: CheckoutPlaceOrderInput!) {
  checkoutPlaceOrder(input: $input) {
    order {
      orderId
      fulfilmentType
      deliveryPeriod { ...ReservedDeliveryPeriod }
      storeV2 { ...Store }
    }
  }
}
"""
    + _DELIVERY_PERIOD_FRAGMENT
    + _STORE_FRAGMENT
)

CANCEL_ORDER = """mutation OrderCancel($input: OrderCancelInput!) {
  orderCancel(input: $input) {
    success
    error { errorMessage reason }
  }
}
"""

CREATE_AMEND_BASKET = (
    "mutation CreateBasket($input: AmendOrderInput!, "
    + BASKET_VARIABLES
    + """) {
  createAmendOrderBasket(input: $input) {"""
    + BASKET_OR_ERROR
    + """  }
}
"""
    + BASKET_FRAGMENT
)

SAVE_AMEND_BASKET = """mutation BasketPageSaveBasket($orderChannel: OrderChannel!) {
  saveAmendOrderBasket(orderChannel: $orderChannel) {
    ... on SaveAmendOrderBasket { succeeded }
    ... on Error { reason errorMessage }
    ... on CreditWorthinessCheckError {
      reason
      errorMessage
      spendLimit { amount currency }
      exceededAmount { amount currency }
    }
  }
}
"""

ORDER_SESSION = (
    """query CheckoutOrderSession($orderId: Float!) {
  checkoutOrderSession(orderId: $orderId) { ...CheckoutOrderSession }
}
"""
    + _ORDER_SESSION_FRAGMENT
)

ORDER_DELIVERY_PERIODS = """query CheckoutOrderSessionDeliveryPeriods($orderId: Float!) {
  checkoutOrderDeliveryPeriods(orderId: $orderId) {
    date
    hasAvailableDeliveryPeriods
    highestPrice { amount currency }
    lowestPrice { amount currency }
    deliveryPeriods {
      available
      priceExDiscount { amount currency }
      priceIncDiscount { amount currency }
      startDateTime
      endDateTime
      cutoffDateTime
      tags
      primaryTag
    }
  }
}
"""

SAVE_ORDER_STORE = """mutation SaveStoreToCheckoutOrderSession($input: SaveStoreToCheckoutOrderSessionInput!) {
  saveStoreToCheckoutOrderSession(input: $input) {
    session {
      collectionStoreV2 { storeId }
      homeDeliveryStoreV2 { storeId }
    }
  }
}
"""

RESERVE_ORDER_DELIVERY_PERIOD = (
    """mutation ReserveCheckoutOrderDeliveryPeriod($input: ReserveCheckoutOrderDeliveryPeriodInput!) {
  reserveCheckoutOrderDeliveryPeriod(input: $input) {
    session { ...CheckoutOrderSession }
  }
}
"""
    + _ORDER_SESSION_FRAGMENT
)

UPDATE_ORDER = """mutation CheckoutUpdateOrder($input: CheckoutUpdateOrderInput!) {
  checkoutUpdateOrder(input: $input) {
    orderId
  }
}
"""

SAVE_ORDER = """mutation OrderPagesSaveOrder($input: SaveOrderInput!) {
  saveOrder(input: $input) {
    orderId
  }
}
"""
