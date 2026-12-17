"""Show and change the Jumbo basket with the tokens from login.py.

python examples/basket.py show
python examples/basket.py search halfvolle melk
python examples/basket.py set 305425PAK 2
"""

import argparse
import asyncio
from pathlib import Path

from aiojumbo import Basket, Jumbo, Tokens

TOKEN_FILE = Path.home() / ".config" / "jumbo" / "tokens.json"


async def store_tokens(tokens: Tokens) -> None:
    """Store the tokens after a refresh."""
    TOKEN_FILE.write_bytes(tokens.to_jsonb())


def print_basket(basket: Basket) -> None:
    """Print the lines of a basket."""
    for line in basket.lines:
        print(f"{line.quantity:g} x {line.details.title if line.details else line.sku} [{line.sku}] (line {line.id})")
    totals = basket.calculation.totals if basket.calculation else None
    print(f"{len(basket.lines)} lines, to pay: {totals.total_to_pay.amount if totals and totals.total_to_pay else 'unknown'}")


async def run(args: argparse.Namespace) -> None:
    """Run a command."""
    tokens = Tokens.from_json(TOKEN_FILE.read_bytes()) if TOKEN_FILE.exists() else None
    async with Jumbo(tokens, token_update_callback=store_tokens) as jumbo:
        if args.command == "search":
            result = await jumbo.search(" ".join(args.terms), limit=10)
            for product in result.products:
                price = product.price.price / 100 if product.price else 0
                print(f"{product.sku:12} {price:7.2f}  {product.title} ({product.subtitle})")
        elif args.command == "set":
            print_basket(await jumbo.set_basket_quantity(args.sku, args.quantity))
        else:
            print_basket(await jumbo.get_basket())


def main() -> None:
    """Parse the command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show", help="show the basket")
    commands.add_parser("search", help="search products").add_argument("terms", nargs="+")
    set_quantity = commands.add_parser("set", help="set how many of a product are in the basket; 0 removes it")
    set_quantity.add_argument("sku")
    set_quantity.add_argument("quantity", type=int)
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
