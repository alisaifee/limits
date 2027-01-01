from __future__ import annotations

import pytest

from limits.storage import storage_from_string
from tests.utils import ALL_STORAGES_ASYNC


class TestRedisStorage:
    @pytest.mark.parametrize(
        "uri, args, fixture",
        [
            storage
            for name, storage in ALL_STORAGES_ASYNC.items()
            if name in {"redis", "redis-cluster", "redis-sentinel"}
        ],
    )
    async def test_custom_prefix(self, uri, args, fixture):
        storage = storage_from_string(uri, **args, key_prefix="my-custom-prefix")
        assert 1 == await storage.incr("test", 10)
        assert fixture.get("my-custom-prefix:test") == b"1"

    @pytest.mark.parametrize("uri, args, fixture", [ALL_STORAGES_ASYNC["redis"]])
    async def test_incr_sets_expiry_in_same_command(
        self, uri, args, fixture, monkeypatch
    ):
        storage = storage_from_string(uri, **args)

        async def expire(*_args, **_kwargs):
            raise ConnectionError("expire sent as a separate command")

        monkeypatch.setattr(storage.bridge.get_connection(), "expire", expire)

        assert 1 == await storage.incr("test", 10)
        assert 0 < fixture.ttl("LIMITS:test") <= 10


@pytest.mark.parametrize(
    "scheme, implementation",
    [("redis", "redispy"), ("valkey", "valkey"), ("redis", "coredis")],
)
class TestRedisStorageClose:
    @pytest.mark.parametrize(
        "location",
        [
            "://localhost:6379",
            "+cluster://localhost:7000",
            "+sentinel://localhost:26379,localhost:26380/mymaster",
        ],
    )
    async def test_aclose(self, scheme, implementation, location, mocker):
        storage = storage_from_string(
            f"async+{scheme}{location}", implementation=implementation
        )
        bridge = storage.bridge
        clients = [bridge.storage]
        if location.startswith("+sentinel"):
            clients.extend([bridge.storage_replica, *bridge.sentinel.sentinels])

        if implementation == "coredis":
            disconnects = [
                mocker.spy(client.connection_pool, "disconnect") for client in clients
            ]
            await storage.aclose()
            for disconnect in disconnects:
                disconnect.assert_called_once_with()
        else:
            closes = [mocker.spy(client, "aclose") for client in clients]
            await storage.aclose()
            for close in closes:
                close.assert_awaited_once_with()

    async def test_aclose_preserves_shared_pool(self, scheme, implementation, mocker):
        uri = f"async+{scheme}://localhost:6379"
        owner = storage_from_string(uri, implementation=implementation)
        pool = owner.bridge.get_connection().connection_pool
        storage = storage_from_string(
            uri, implementation=implementation, connection_pool=pool
        )
        disconnect = mocker.spy(pool, "disconnect")

        await storage.aclose()
        disconnect.assert_not_called()

        await owner.aclose()
        disconnect.assert_called_once()
