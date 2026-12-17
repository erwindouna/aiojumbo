"""GraphQL documents for the Jumbo customer."""

CUSTOMER_DETAILS = """
query CustomerDetails($customerId: ID!) {
  customer(id: $customerId) {
    contactInformation {
      name { firstName middleName lastName }
      email
      addresses { houseNumber addition postalCode street typeCode city country }
    }
    customerPreference {
      communication { deliveryNote }
      store { homeStore { complexNumber name city } }
    }
  }
}
"""

GET_PROFILE = """
query GetProfile {
  getProfile {
    customerId
    type
    name { givenName }
    email
    loyaltyCard { number }
  }
}
"""

GET_CUSTOMER_PROMOTIONS = """
query GetCustomerPromotions {
  getCustomerPromotions {
    id
    title
    description
    active
    canBeRedeemed
    employeePromotion
    packingState
    spendType
    startDate
    expirationDate
    personalizedStartDate
    personalizedEndDate
    minimumSpent
    percentageDiscount
    eurosDiscount
    extraMoneyAmount
  }
}
"""
