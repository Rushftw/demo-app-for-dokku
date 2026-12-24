import asyncio
import logging
import random

from fastapi import FastAPI, HTTPException
from opentelemetry import trace

from src.config import settings
from src.services import postgres_service
from src.services.visits_service import register_visit, get_visits
from src.telemetry import setup_telemetry

app = FastAPI()
setup_telemetry(app)

logger = logging.getLogger("demo-app")
tracer = trace.get_tracer("demo-app")


@app.get("/")
async def root():
    await register_visit("root")

    visits_count = await get_visits("root")
    logger.info("Root page opened, visits: %s", visits_count)

    return {
        "message": "Hello World from ci/cd - deployed by Rush",
        "visits count": visits_count,
        "pod": postgres_service.POD_NAME,
    }


@app.get("/health")
async def health():
    """Kubernetes calls this every few seconds to check that the pod is alive."""
    return {"status": "ok"}


@app.get("/stats")
async def stats():
    """Visits per pod, read from the database replica (Kubernetes only)."""
    if not settings.db_read_host:
        raise HTTPException(404, "No PostgreSQL here, this page works on Kubernetes")

    return await postgres_service.get_stats()


@app.get("/hello/{name}")
async def say_hello(name: str):
    await register_visit("hello")

    visits_count = await get_visits("hello")
    logger.info("Said hello to %s, visits: %s", name, visits_count)

    return {"message": f"Hello {name}", "visits count": visits_count}


@app.get("/slow")
async def slow():
    """Slow on purpose, so there is a long trace to look at in Jaeger."""
    await register_visit("slow")

    # Our own span: it shows up as a separate bar inside the request's trace.
    with tracer.start_as_current_span("slow_work"):
        seconds = random.uniform(0.5, 1.5)
        await asyncio.sleep(seconds)

    logger.warning("Slow request took %.2f seconds", seconds)

    return {"message": "That was slow", "seconds": round(seconds, 2)}


@app.get("/error")
async def error():
    """Broken on purpose, so there is an error to find in the logs and traces."""
    await register_visit("error")

    try:
        return {"result": 1 / 0}
    except ZeroDivisionError:
        logger.exception("Something broke in /error")
        raise
