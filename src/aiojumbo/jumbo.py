"""Asynchronous Python client for Jumbo."""

from aiojumbo.endpoints.basket import BasketMixin
from aiojumbo.endpoints.products import ProductsMixin


class Jumbo(
    ProductsMixin,
    BasketMixin,
):
    """Client for the Jumbo API."""
