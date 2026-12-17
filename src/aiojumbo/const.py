"""Constants for aiojumbo."""

AUTH_URL = "https://auth.jumbo.com"
AUTHORIZE_PATH = "/authorize"
OAUTH_PATH = "/oauth/token"

CLIENT_ID = "JxF3wi1b7MOTd9qXutaxqd9uHt4KmG3U"
AUDIENCE = "https://jumbo.com/web"
REDIRECT_URI = "jumbo://callbacks/login"
SCOPE = "openid profile email offline_access"
CUSTOMER_ID_CLAIM = "https://jumbo.com/customerId"

GRAPHQL_URL = "https://www.jumbo.com/api/graphql"
CLIENT_NAME = "JUMBO_MOBILE"
CLIENT_VERSION = "40.0.0"
ORDER_CHANNEL = "MOBILE_WEB"

# Refresh the access token this many seconds before it expires
TOKEN_EXPIRY_MARGIN = 60
