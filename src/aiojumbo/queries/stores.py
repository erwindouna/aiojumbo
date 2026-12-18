"""GraphQL documents for Jumbo stores."""

_DAYS = " ".join(f"{day} {{ opensAt closesAt }}" for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"))

# Jumbo fails the whole list when it also has to fetch the contact details, so only the detail query asks for them
_STORE_FIELDS = f"""
    storeId
    complexNumber
    name
    websiteURL
    openingHours {{
      {_DAYS}
      exceptions {{ startsOn endsOn reason }}
    }}
    location {{
      address {{ street houseNumber postalCode city }}
      latitude
      longitude
    }}
    facilities {{
      locationType
      cookingStudio
      dryCleaning
      flowers
      kitchen
      liquorService
      parking
      pharmacy
      photoService
      pickUpType
      postOffice
      selfCheckout
      selfScan
      wifi
    }}
    commerce {{
      inStore {{ available }}
      homeDelivery {{ available }}
      collection {{ available }}
    }}
"""

GET_STORE = f"""
query GetStoreById($storeId: String!) {{
  storeV2(storeId: $storeId) {{
    {_STORE_FIELDS}
    contact {{ phoneNumber }}
  }}
}}
"""

GET_STORE_BY_SLUG = f"""
query GetStoreBySlug($slug: String!) {{
  storeBySlug(slug: $slug) {{
    {_STORE_FIELDS}
    contact {{ phoneNumber }}
  }}
}}
"""

STORE_LIST = f"""
query GetStoreList($input: StoresByCoordinatesInput!) {{
  storesByCoordinates(input: $input) {{
    stores {{
      distance
      {_STORE_FIELDS}
    }}
    totalCount
    totalPages
    page
  }}
}}
"""
