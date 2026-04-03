import os
import asyncpg
import pybreaker
from fastapi import FastAPI, Header, HTTPException, Request
from typing import Optional
from fastapi.responses import JSONResponse

app = FastAPI()

DATABASE_URL = os.getenv("DATABASE_URL")

free_pool = None
pro_pool = None
enterprise_pool = None

# Circuit breakers
free_breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=30)
pro_breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=30)
enterprise_breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=30)

# Simple in-memory rate counters
rate_counter = {
    "free": 0,
    "pro": 0,
}

@app.on_event("startup")
async def startup():
    global free_pool, pro_pool, enterprise_pool

    free_pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)
    pro_pool = await asyncpg.create_pool(DATABASE_URL, min_size=5, max_size=20)
    enterprise_pool = await asyncpg.create_pool(DATABASE_URL, min_size=10, max_size=50)


@app.get("/health")
async def health():
    return {"status": "healthy"}


def get_pool(tier):
    if tier == "free":
        return free_pool
    elif tier == "pro":
        return pro_pool
    elif tier == "enterprise":
        return enterprise_pool


def get_breaker(tier):
    if tier == "free":
        return free_breaker
    elif tier == "pro":
        return pro_breaker
    elif tier == "enterprise":
        return enterprise_breaker


@app.get("/api/data")
async def get_data(request: Request,
                   x_tenant_tier: Optional[str] = Header(None),
                   force_error: Optional[bool] = False):

    if x_tenant_tier not in ["free", "pro", "enterprise"]:
        raise HTTPException(status_code=400,
                            detail="Invalid or missing X-Tenant-Tier header")

    # Rate limiting
    if x_tenant_tier == "free":
        rate_counter["free"] += 1
        if rate_counter["free"] > 100:
            raise HTTPException(status_code=429, detail="Too Many Requests")

    if x_tenant_tier == "pro":
        rate_counter["pro"] += 1
        if rate_counter["pro"] > 1000:
            raise HTTPException(status_code=429, detail="Too Many Requests")

    pool = get_pool(x_tenant_tier)
    breaker = get_breaker(x_tenant_tier)

    async def db_call():
        if force_error:
            raise Exception("Simulated DB failure")

        async with pool.acquire() as connection:
            rows = await connection.fetch(
                "SELECT id, tier, payload, created_at FROM tenant_data WHERE tier=$1",
                x_tenant_tier
            )

        result = []
        for row in rows:
            result.append({
                "id": row["id"],
                "tier": row["tier"],
                "payload": row["payload"],
                "created_at": str(row["created_at"])
            })

        return result

    try:
        return breaker.call(lambda: None) or await db_call()

    except pybreaker.CircuitBreakerError:
        raise HTTPException(status_code=503,
                            detail="Circuit breaker open for this tier")


@app.get("/metrics/bulkheads")
async def bulkhead_metrics():

    def pool_stats(pool):
        return {
            "active": 0,
            "idle": 0,
            "pending": 0,
            "max": pool._maxsize
        }

    def breaker_stats(breaker):
        return {
        "state": breaker.current_state,
        "failures": breaker.fail_counter
    }

    return {
        "free": {
            "connectionPool": pool_stats(free_pool),
            "threadPool": {
                "active": 0,
                "queued": 0,
                "poolSize": 10
            },
            "circuitBreaker": breaker_stats(free_breaker)
        },
        "pro": {
            "connectionPool": pool_stats(pro_pool),
            "threadPool": {
                "active": 0,
                "queued": 0,
                "poolSize": 30
            },
            "circuitBreaker": breaker_stats(pro_breaker)
        },
        "enterprise": {
            "connectionPool": pool_stats(enterprise_pool),
            "threadPool": {
                "active": 0,
                "queued": 0,
                "poolSize": 60
            },
            "circuitBreaker": breaker_stats(enterprise_breaker)
        }
    }