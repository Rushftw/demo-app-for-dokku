"""Visits in PostgreSQL (used on Kubernetes).

There are two databases: the PRIMARY takes all writes, and the REPLICA is a live
copy of it that we only read from. That is why there are two connection pools.
"""

import socket

import asyncpg

from src.config import settings

# On Kubernetes this is the pod's name, for example demo-app-7c9d8b6f5-x2x4k.
POD_NAME = socket.gethostname()

pools = {}


async def get_pool(host: str):
    if host not in pools:
        pools[host] = await asyncpg.create_pool(
            host=host,
            user=settings.db_user,
            password=settings.db_password,
            database=settings.db_name,
            min_size=0,
            max_size=5,
            timeout=5,
        )

    return pools[host]


async def add_visit(endpoint: str):
    """Write one visit to the PRIMARY and remember which pod handled it."""
    pool = await get_pool(settings.db_write_host)
    await pool.execute(
        "INSERT INTO visits (endpoint, pod) VALUES ($1, $2)", endpoint, POD_NAME
    )


async def count_visits(endpoint: str):
    # Asks the primary, because the replica can be a few milliseconds behind.
    pool = await get_pool(settings.db_write_host)

    return await pool.fetchval(
        "SELECT count(*) FROM visits WHERE endpoint = $1", endpoint
    )


async def get_stats():
    """Read from the REPLICA: how many visits did each pod handle?"""
    pool = await get_pool(settings.db_read_host)

    async with pool.acquire() as conn:
        # PostgreSQL itself tells us if we are talking to a replica.
        is_replica = await conn.fetchval("SELECT pg_is_in_recovery()")
        rows = await conn.fetch(
            "SELECT pod, count(*) AS visits FROM visits GROUP BY pod ORDER BY pod"
        )

    return {
        "read from": "replica" if is_replica else "primary",
        "total visits": sum(row["visits"] for row in rows),
        "visits per pod": {row["pod"]: row["visits"] for row in rows},
    }
