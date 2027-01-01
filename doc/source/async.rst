=============
Async Support
=============

The namespace ``limits.aio``  mirrors ``limits.storage`` and ``limits.strategies``
with async variants.

The following async storage backends are implemented:

- In-Memory
- Redis (via `coredis <https://coredis.readthedocs.org>`_
  or `redis-py <https://redis-py.readthedocs.io>`_. Refer to
  :paramref:`limits.aio.storage.RedisStorage.implementation` for
  details on selecting the dependency)
- Memcached (via `memcachio <https://memcachio.readthedocs.org>`_)
- MongoDB (via `motor <https://motor.readthedocs.org>`_)

Quick start
===========

This example demonstrates the subtle differences in the ``limits.aio`` namespace:

.. code::

   from limits import parse
   from limits.storage import storage_from_string
   from limits.aio.strategies import MovingWindowRateLimiter

   redis = storage_from_string("async+redis://localhost:6379")

   moving_window = MovingWindowRateLimiter(redis)
   one_per_minute = parse("1/minute")

   async def hit():
      return await moving_window.hit(one_per_minute, "test_namespace", "foo")


Closing Redis and Valkey connections
====================================

When your application shuts down, call
:meth:`~limits.aio.storage.RedisStorage.aclose` after the last request and
before closing the event loop. This releases the connections owned by the
storage without clearing any rate limit counters.

.. code-block:: python

   async def main():
      try:
         await hit()
      finally:
         await redis.aclose()

If you pass a shared ``connection_pool``, the application remains responsible
for closing it after all clients have finished using it.


Refer to :ref:`api:async storage` for more implementation details of the async
storage backends, and :ref:`api:async strategies` for the async rate limit strategies API.

