"""GraphQL documents for changes to the Jumbo account."""

CUSTOMER_UPDATE = """
mutation customerUpdate($input: CustomerUpdateInput!) {
  customerUpdate(input: $input) {
    code
    success
    error { errorMessage }
  }
}
"""

CUSTOMER_UPDATE_PUSH_NOTIFICATION = """
mutation CustomerUpdatePushNotification($input: CustomerUpdateInput!) {
  customerUpdate(input: $input) {
    code
    success
    error { errorMessage }
  }
}
"""

STORE_COMPLEX_NUMBER = """
query getComplexNumber($storeId: String!) {
  storeV2(storeId: $storeId) {
    name
    storeId
    complexNumber
    location { address { city } }
  }
}
"""

UPDATE_FAVORITE_STORE = """
mutation updateCustomerFavoriteStoreMutation($customerId: String!, $customer: UpdateCustomerInput!) {
  updateCustomer(customerId: $customerId, customer: $customer) {
    status
    customer {
      preference {
        store { homeStore { city complexNumber name } }
      }
    }
  }
}
"""

UPDATE_EMAIL = """
mutation updateCustomerEmail($customerId: String!, $currentEmail: String!, $newEmail: String!, $password: String!) {
  updateUsername(
    customerId: $customerId
    usernameInput: { username: $currentEmail, newUsername: $newEmail, password: $password }
  ) {
    status
  }
}
"""

_DIETARY_FLAGS = (
    "active",
    "noLactose",
    "noGluten",
    "noMilk",
    "noWheat",
    "noTreenut",
    "noSoy",
    "noPeanut",
    "noCrustacean",
    "noEgg",
    "noMolluscs",
    "noFish",
    "noSulphites",
    "noLupin",
    "noMustard",
    "noSesame",
    "noCelery",
)

DIETARY_PREFERENCES = f"""
query fetchDietaryPreference($customerId: String) {{
  cdmCustomer(customerId: $customerId) {{
    preference {{
      dietary {{ {" ".join(_DIETARY_FLAGS)} }}
    }}
  }}
}}
"""

UPDATE_DIETARY_PREFERENCES = f"""
mutation updateDietaryPreferences($customerId: String!, {", ".join(f"${flag}: Boolean" for flag in _DIETARY_FLAGS)}) {{
  updatePreferences(
    customerId: $customerId
    preferences: {{ dietary: {{ {", ".join(f"{flag}: ${flag}" for flag in _DIETARY_FLAGS)} }} }}
  ) {{
    status
  }}
}}
"""

ADDRESS_SEARCH = """
query AddressSearch($input: AddressSearchInput!) {
  addressSearch(input: $input) {
    addresses {
      street
      postalCode
      houseNumber
      addition
      city
      latitude
      longitude
    }
  }
}
"""
