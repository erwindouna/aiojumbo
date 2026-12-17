"""Conftest for the aiojumbo tests."""

import time
from typing import TYPE_CHECKING

import pytest
from aiohttp import ClientSession
from syrupy.assertion import SnapshotAssertion

from aiojumbo import Jumbo, Tokens

from .syrupy import JumboSnapshotExtension

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


@pytest.fixture(name="snapshot")
def snapshot_assertion(snapshot: SnapshotAssertion) -> SnapshotAssertion:
    """Return snapshot assertion fixture with the Jumbo extension."""
    return snapshot.use_extension(JumboSnapshotExtension)


@pytest.fixture(name="tokens")
def tokens_fixture() -> Tokens:
    """Return tokens that are valid for an hour."""
    return Tokens(access_token="access", refresh_token="refresh", expires_at=time.time() + 3600, customer_id="12345")


@pytest.fixture(name="jumbo_client")
async def client(tokens: Tokens) -> AsyncGenerator[Jumbo]:
    """Return a logged-in aiojumbo client."""
    async with ClientSession() as session, Jumbo(tokens, session=session) as jumbo_client:
        yield jumbo_client
