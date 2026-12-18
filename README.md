<!-- PROJECT SHIELDS -->

[![GitHub Release][releases-shield]][releases]
[![Python Versions][python-versions-shield]][pypi]
![Project Stage][project-stage-shield]
![Project Maintenance][maintenance-shield]
[![License][license-shield]](LICENSE)

[![GitHub Activity][commits-shield]][commits-url]
[![PyPi Downloads][downloads-shield]][downloads-url]
[![GitHub Last Commit][last-commit-shield]][commits-url]
[![Open in Dev Containers][devcontainer-shield]][devcontainer]

[![Build Status][build-shield]][build-url]
[![Typing Status][typing-shield]][typing-url]

Asynchronous Python client for the Jumbo supermarket.

## About

An asynchronous Python client for the API behind the [Jumbo](https://www.jumbo.com/) app, built for a Home Assistant integration.

| Area | Examples |
| --- | --- |
| Products | search with paging, sorting and facets, lookup by SKU or barcode (EAN), product details, alternatives for a product, category (department) and promotions of a product, search suggestions; no login needed |
| Recipes | search recipes, a recipe for a number of portions with its ingredients and the products linked to them; no login needed |
| Basket | read the basket with totals and minimum order value, add one or several products at once, change quantities, swap a product for another one, remove products, empty the basket |
| Lists | your product lists, previously bought products and a search within them, the in-store shopping list |
| Orders | open and past orders, delivery time, store receipts, available and reserved delivery periods |
| Checkout | address, delivery or pickup, store, delivery period, voucher codes, place an order |
| Changing orders | cancel an order, change its products, its delivery period or its voucher codes |
| Customer | name, email, addresses, favourite store, loyalty profile, personal promotions |
| Account | change name, phone number, addresses, delivery note, email, communication and dietary preferences, favourite store |

This is not an official Jumbo API. It can change or stop working at any time, and it is meant for your own account only. Placing an order is a real order: Jumbo's checkout has no payment step, you pay on delivery or at pickup.

## Installation

```bash
pip install aiojumbo
```

## Logging in

Jumbo has no login with only an email address and a password for other apps. You log in once in a browser; after that the client keeps the session alive.

```python
import asyncio

from aiohttp import ClientSession

from aiojumbo import async_request_tokens, create_authorization_request


async def main() -> None:
    """Log in once and print the tokens to store."""
    request = create_authorization_request()
    print(f"Open this address in a browser and log in:\n{request.url}")
    redirect = input("Paste the jumbo://callbacks/login?code=... address the login ended on: ")
    async with ClientSession() as session:
        tokens = await async_request_tokens(session, request, redirect)
    print(tokens.to_json())


if __name__ == "__main__":
    asyncio.run(main())
```

The login ends on an address that starts with `jumbo://`, which only the Jumbo app can open. A desktop browser shows an error instead; the address is in the developer tools of the browser (network or console tab).

Jumbo replaces the refresh token every time it is used. Pass a `token_update_callback` and store the tokens it receives, otherwise the next start has to log in again.

## Example

```python
import asyncio

from aiojumbo import Jumbo, Tokens


async def store_tokens(tokens: Tokens) -> None:
    """Store the tokens after a refresh."""


async def main() -> None:
    """Add a product to the basket."""
    tokens = Tokens.from_json(...)
    async with Jumbo(tokens, token_update_callback=store_tokens) as jumbo:
        product = await jumbo.find_product("halfvolle melk")
        if product is None:
            return
        basket = await jumbo.set_basket_quantity(product.sku, 2)
        for line in basket.lines:
            print(line.quantity, line.details.title if line.details else line.sku)


if __name__ == "__main__":
    asyncio.run(main())
```

Prices are in cents. `Jumbo()` without tokens can only search products and recipes.

### Recipes and departments

```python
async with Jumbo(tokens) as jumbo:
    recipe = await jumbo.get_recipe("506082", portions=2)
    if recipe is not None:
        await jumbo.add_basket_lines(recipe.basket_lines())
    products = await jumbo.get_products(["305425PAK", "82080NET"])
    by_department = sorted(products, key=lambda product: product.root_category or "")
```

`get_products` returns the `root_category` (the department, such as "Zuivel, boter en eieren") and the full category path in `categories` of each product, for example to sort a shopping list by department. `basket_lines()` turns the ingredients of a recipe into basket lines the way the app does; ingredients without an orderable product are left out. `promotions` of a product hold the promotion labels (`text`, such as "1+1 gratis"), its start and end and the maximum quantity; `price.promo_price` is only set for a promotion with a fixed lower price. `get_product_alternatives` returns what Jumbo suggests instead of a product, and `swap_basket_line` replaces the product of a basket line by one of them. The scripts in [examples](examples) log in once and then show or change the basket from the command line.

### Stores and barcodes

```python
from datetime import date

async with Jumbo() as jumbo:
    stores = await jumbo.search_stores(52.0907, 5.1214, distance=5)
    store = await jumbo.get_store(stores.stores[0].store_id)
    if store is not None:
        today = store.for_date(date.today())
        print(store.name, "closed" if today.closed else f"{today.opens_at:%H:%M}-{today.closes_at:%H:%M}", today.reason or "")
    product = await jumbo.get_product_by_barcode("8711715880154")
```

Stores work without a login. `search_stores` returns the supermarkets near a location, nearest first, with their `distance` in kilometres; pass `location_types` for pick-up points. `get_store_by_slug` takes the page of a store on jumbo.com. `for_date` gives the opening hours of a day as local times (Europe/Amsterdam), including holiday hours: `special` and `reason` (such as "Kerstavond") are set when they differ from the regular hours, and `is_open_at` tells whether the store is open at a moment. With a login, `get_favorite_store_id` returns the id of the favourite store, when Jumbo has it.

`get_product_by_barcode` finds a product by its EAN-13, EAN-8, UPC-A or GTIN-14 barcode, the way the scanner in the app does; check `orderable` before adding it to the basket.

## Contributing

This is an active open-source project. We are always open to people who want to
use the code or contribute to it.

We've set up a separate document for our
[contribution guidelines](CONTRIBUTING.md).

Thank you for being involved! :heart_eyes:

## Setting up development environment

The simplest way to begin is by utilizing the [Dev Container][devcontainer]
feature of Visual Studio Code or by opening a CodeSpace directly on GitHub.
By clicking the button below you immediately start a Dev Container in Visual Studio Code.

[![Open in Dev Containers][devcontainer-shield]][devcontainer]

This Python project relies on [UV][uv] as its dependency manager,
providing comprehensive management and control over project dependencies.

### Installation

Install all packages, including all development requirements:

```bash
uv sync --all-groups && prek install
```

_UV creates by default an virtual environment where it installs all necessary pip packages_.

### Pre-commit

This repository uses the [pre-commit][pre-commit] framework, all changes
are linted and tested with each commit. To setup the pre-commit check, run:

```bash
uv run prek install
```

And to run all checks and tests manually, use the following command:

```bash
uv run prek run --all-files
```

### Testing

It uses [pytest](https://docs.pytest.org/en/stable/) as the test framework. To run the tests:

```bash
uv run pytest
```

To update the [syrupy](https://github.com/tophat/syrupy) snapshot tests:

```bash
uv run pytest --snapshot-update
```

## License

MIT License

Copyright (c) 2026 Erwin Douna

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

<!-- LINKS FROM PLATFORM -->

<!-- MARKDOWN LINKS & IMAGES -->

[build-shield]: https://github.com/erwindouna/aiojumbo/actions/workflows/tests.yaml/badge.svg
[build-url]: https://github.com/erwindouna/aiojumbo/actions/workflows/tests.yaml
[commits-shield]: https://img.shields.io/github/commit-activity/y/erwindouna/aiojumbo.svg
[commits-url]: https://github.com/erwindouna/aiojumbo/commits/main
[devcontainer-shield]: https://img.shields.io/static/v1?label=Dev%20Containers&message=Open&color=blue&logo=visualstudiocode
[devcontainer]: https://vscode.dev/redirect?url=vscode://ms-vscode-remote.remote-containers/cloneInVolume?url=https://github.com/erwindouna/aiojumbo
[downloads-shield]: https://img.shields.io/pypi/dm/aiojumbo
[downloads-url]: https://pypistats.org/packages/aiojumbo
[last-commit-shield]: https://img.shields.io/github/last-commit/erwindouna/aiojumbo.svg
[license-shield]: https://img.shields.io/github/license/erwindouna/aiojumbo.svg
[project-stage-shield]: https://img.shields.io/badge/project%20stage-experimental-yellow.svg
[maintenance-shield]: https://img.shields.io/maintenance/yes/2026.svg
[pypi]: https://pypi.org/project/aiojumbo/
[python-versions-shield]: https://img.shields.io/pypi/pyversions/aiojumbo
[releases-shield]: https://img.shields.io/github/release/erwindouna/aiojumbo.svg
[releases]: https://github.com/erwindouna/aiojumbo/releases
[typing-shield]: https://github.com/erwindouna/aiojumbo/actions/workflows/typing.yaml/badge.svg
[typing-url]: https://github.com/erwindouna/aiojumbo/actions/workflows/typing.yaml
[uv]: https://docs.astral.sh/uv/
[pre-commit]: https://pre-commit.com
