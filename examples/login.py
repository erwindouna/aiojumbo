"""Log in to Jumbo once and store the tokens for the other examples."""

import asyncio
from pathlib import Path

from aiohttp import ClientSession

from aiojumbo import AuthorizationRequest, Tokens, async_request_tokens, create_authorization_request

TOKEN_FILE = Path.home() / ".config" / "jumbo" / "tokens.json"


def store_tokens(tokens: Tokens) -> None:
    """Store the tokens, readable by the owner only."""
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.touch(mode=0o600)
    TOKEN_FILE.write_bytes(tokens.to_jsonb())


async def request_tokens(request: AuthorizationRequest, redirect: str) -> Tokens:
    """Finish the login."""
    async with ClientSession() as session:
        return await async_request_tokens(session, request, redirect)


def main() -> None:
    """Run the login."""
    request = create_authorization_request()
    print("1. Open the developer tools of your browser (F12) on the network tab and keep the log.")
    print(f"2. Open this address and log in:\n\n{request.url}\n")
    print("3. The login ends on an address the browser can't open. Copy it from the network tab or the console;")
    print("   it starts with jumbo://callbacks/login?code=")
    redirect = input("\nPaste the address: ")
    tokens = asyncio.run(request_tokens(request, redirect))
    store_tokens(tokens)
    print(f"Logged in as customer {tokens.customer_id}; tokens stored in {TOKEN_FILE}")


if __name__ == "__main__":
    main()
