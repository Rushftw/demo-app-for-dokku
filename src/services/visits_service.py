from src.services.redis_service import get_redis
from src.telemetry import visits_counter


async def register_visit(endpoint: str):
    conn = await get_redis()
    visits_counter.add(1, {"endpoint": endpoint})

    return await conn.incr(endpoint)


async def get_visits(endpoint: str):
    conn = await get_redis()
    value = await conn.get(endpoint)

    return int(value) if value is not None else 0
