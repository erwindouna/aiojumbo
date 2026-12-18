"""Asynchronous Python client for Jumbo."""

from aiojumbo.endpoints.account import AccountMixin
from aiojumbo.endpoints.basket import BasketMixin
from aiojumbo.endpoints.catalog import CatalogMixin
from aiojumbo.endpoints.checkout import CheckoutMixin
from aiojumbo.endpoints.customer import CustomerMixin
from aiojumbo.endpoints.lists import ListsMixin
from aiojumbo.endpoints.orders import OrdersMixin
from aiojumbo.endpoints.recipes import RecipesMixin
from aiojumbo.endpoints.stores import StoresMixin


class Jumbo(
    CatalogMixin,
    RecipesMixin,
    StoresMixin,
    CheckoutMixin,
    BasketMixin,
    ListsMixin,
    OrdersMixin,
    CustomerMixin,
    AccountMixin,
):
    """Client for the Jumbo API."""
