"""GraphQL documents for Jumbo orders, delivery slots and receipts."""

_ADDRESS_FRAGMENT = """
fragment Address on Address {
  street
  postalCode
  houseNumber
  addition
  city
}
"""

_STORE_FRAGMENT = """
fragment Store on StoreV2 {
  storeId
  name
  location { address { houseNumber postalCode street city } }
}
"""

_ORDER_SUMMARY_FRAGMENT = (
    """
fragment OrderSummaryV2 on OrderSummaryV2 {
  orderId
  customerId
  deliveryDate
  deliveryAddress { ...Address }
  reservationId
  reservation { cutoffDateTime startDateTime endDateTime }
  creationTime
  fulfilmentType
  status
  totalToPay { amount currency }
}
"""
    + _ADDRESS_FRAGMENT
)

_ORDERS_PAGE = """{
    orders { ...OrderSummaryV2 }
    totalCount
    pageCount
    page
    totalPages
    hasNext
    hasPrevious
  }"""

ORDERS = (
    """query OrdersPageOrders($input: OrdersV2Input!) {
  ordersV2(input: $input) """
    + _ORDERS_PAGE
    + """
}
"""
    + _ORDER_SUMMARY_FRAGMENT
)

NEXT_ORDERS = (
    """query RocOrders {
  editableOrders: ordersV2(input: {direction: ASC, limit: 1, statusCategory: OPEN}) {
    orders { ...RocOrderSummary }
  }
  processingOrders: ordersV2(input: {direction: ASC, limit: 1, statusCategory: PROCESSING}) {
    orders { ...RocOrderSummary }
  }
}

fragment RocOrderSummary on OrderSummaryV2 {
  orderId
  customerId
  deliveryDate
  fulfilmentType
  status
  deliveryAddress { ...Address }
  reservation { cutoffDateTime startDateTime endDateTime }
}
"""
    + _ADDRESS_FRAGMENT
)

ORDER = (
    """query OrderPagesOrder($orderId: Float!, $mergeItemsWithSameSkuAndPrice: Boolean! = true) {
  order(orderId: $orderId, options: {mergeItemsWithSameSkuAndPrice: $mergeItemsWithSameSkuAndPrice}) {
    orderId
    customerId
    deliveryDate
    fulfilmentType
    hasAgeRestrictedItems
    paymentLink { url isAuthorized }
    fulfilmentData {
      reservationId
      startTime
      endTime
      storeId
      storeV2 { ...Store }
      displayAddress { ...Address }
    }
    paymentMethod
    items {
      lineNumber
      sku
      quantity
      orderedQuantity
      pickedQuantity
      unit
      linePriceExDiscount { amount currency }
      linePriceIncDiscount { amount currency }
      substitution { substitutedBy substituteFor }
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
    progress { orderChannel cutoffTime status collectedTime }
    progressHelpers { hasPassedCutoffTime isCancelled isCompleted isClosed isEditable isReadyForDelivery }
    calculatedTotals {
      totalToPay { amount currency }
      shippingCosts { amount currency }
      itemTotal { amount currency }
      deposit { totalDeposit { amount currency } }
      discounts { totalDiscounts { amount currency } }
    }
  }
}
"""
    + _STORE_FRAGMENT
    + _ADDRESS_FRAGMENT
)

ORDER_ETA = """query GetEta($orderId: String!) {
  getEtaDeliveryWindow(orderId: $orderId) {
    __typename
    ... on EtaDeliveryWindowResponseSuccess {
      estimatedDeliveryWindow { startDateTime endDateTime }
      numberOfStopsAhead
      state
    }
  }
}
"""

RESERVED_DELIVERY_PERIODS = """query BasketPageReservedDeliveryPeriods {
  reservedDeliveryPeriods {
    confirmed { ...Reservation }
    open { ...Reservation }
  }
}

fragment Reservation on ReservedCheckoutDeliveryPeriod {
  reservationId
  orderId
  endDateTime
  startDateTime
  expirationDateTime
  cutoffDateTime
  fulfilmentType
  source
  storeSapId
}
"""

CHECKOUT_SESSION = (
    """query CheckoutSession {
  checkoutSession {
    customerId
    deliveryAddress { ...Address }
    fulfilmentType
    deliveryPeriod {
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
    homeDeliveryStoreV2 { ...Store }
    collectionStoreV2 { ...Store }
    voucherCodes
  }
}
"""
    + _ADDRESS_FRAGMENT
    + _STORE_FRAGMENT
)

DELIVERY_PERIODS = """query CheckoutDeliveryPeriods {
  checkoutDeliveryPeriods {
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

ORDERS_AND_RECEIPTS = (
    """query OnlineOrdersAndStoreReceipts($ordersInput: OrdersV2Input!, $page: Int, $pageSize: Int) {
  storeReceipts: receiptOverview(page: $page, pageSize: $pageSize) {
    totalResults
    pageSize
    currentPage
    receipts {
      transactionId
      purchaseEndOn
      receiptSource
      store { storeId name }
      pointBalance
    }
  }
  onlineOrders: ordersV2(input: $ordersInput) """
    + _ORDERS_PAGE
    + """
}
"""
    + _ORDER_SUMMARY_FRAGMENT
)

RECEIPT = """query GetDigitalReceipt($transactionId: String) {
  receipt(transactionId: $transactionId) {
    receiptImage {
      image
      type
      receiptPoints { earned newBalance oldBalance redeemed }
    }
    store {
      name
      location { address { city houseNumber postalCode street } }
    }
    purchaseEndOn
    receiptSource
    customerDetails { customerId loyaltyCard { number } }
  }
}
"""
