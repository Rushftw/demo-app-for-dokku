from src.config import settings
from src.services import postgres_service
from src.services.redis_service import get_redis
from src.telemetry import visits_counter


async def register_visit(endpoint: str):
    visits_counter.add(1, {"endpoint": endpoint})

    # Kubernetes: PostgreSQL. Dokku and Docker Compose: Redis, as before.
    if settings.db_write_host:
        return await postgres_service.add_visit(endpoint)

    conn = await get_redis()

    return await conn.incr(endpoint)


async def get_visits(endpoint: str):
    if settings.db_write_host:
        return await postgres_service.count_visits(endpoint)

    conn = await get_redis()
    value = await conn.get(endpoint)

    return int(value) if value is not None else 0
