"""Shared Redis connection settings."""

import os

from redis import Redis


REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


def redis_connection() -> Redis:
    return Redis.from_url(
        REDIS_URL,
        socket_connect_timeout=2,
        socket_timeout=2,
        health_check_interval=30,
    )

