# Resilient Multi-Tenant API using Bulkhead Pattern

## Overview

This project implements a resilient multi-tenant REST API using the
**Bulkhead Pattern**. The system isolates resources between tenant tiers
(`free`, `pro`, `enterprise`) to ensure that heavy traffic from lower
tiers does not impact higher tiers.

Key resilience techniques implemented: - Bulkhead pattern (separate
database connection pools per tier) - Rate limiting - Circuit breakers -
Observability via metrics endpoint - Docker containerization

------------------------------------------------------------------------

## Architecture

Client Request  
↓  
FastAPI API Service  
↓  
Tenant Identification (`X-Tenant-Tier` Header)  
↓  
Bulkhead Resource Isolation  

Each tenant tier is isolated using:

- Separate **database connection pools**
- Independent **circuit breakers**
- Tier-specific **rate limiting**

Processing Flow:

Client → FastAPI Router → Tier Detection →  
Bulkhead Isolation →  
Connection Pool (Free / Pro / Enterprise) →  
PostgreSQL Database  

Observability:

The system exposes a monitoring endpoint:


------------------------------------------------------------------------

# Tech Stack

-   Python (FastAPI)
-   PostgreSQL
-   Docker
-   Docker Compose
-   asyncpg (DB pooling)
-   slowapi (rate limiting)
-   pybreaker (circuit breaker)

------------------------------------------------------------------------

# Project Structure

    resilient-api-bulkhead/
    │
    ├── api/
    │   └── app.py
    │
    ├── docker-compose.yml
    ├── Dockerfile
    ├── init-db.sql
    ├── load-test.sh
    ├── .env.example
    └── README.md

------------------------------------------------------------------------

# Environment Variables

Example configuration:

    API_PORT=8080
    DATABASE_URL=postgresql://user:password@db:5432/tenantdb

Copy the example file:

    cp .env.example .env

------------------------------------------------------------------------

# Running the Application

### Build and start services

    docker-compose up --build

Services started: - API → http://localhost:8080 - PostgreSQL → port 5432

------------------------------------------------------------------------

# API Endpoints

## Health Check

    GET /health

Response

    {
      "status": "healthy"
    }

------------------------------------------------------------------------

## Retrieve Tenant Data

    GET /api/data

Header required:

    X-Tenant-Tier: free
    X-Tenant-Tier: pro
    X-Tenant-Tier: enterprise

Example:

    curl -H "X-Tenant-Tier: free" http://localhost:8080/api/data

------------------------------------------------------------------------

# Rate Limiting

  Tier         Limit
  ------------ -------------------
  Free         100 requests/min
  Pro          1000 requests/min
  Enterprise   Unlimited

Exceeded limit response:

    429 Too Many Requests

------------------------------------------------------------------------

# Circuit Breaker

Each tier has an independent circuit breaker.

Trigger simulation:

    /api/data?force_error=true

If too many failures occur:

    503 Service Unavailable

------------------------------------------------------------------------

# Metrics Endpoint

    GET /metrics/bulkheads

Example response:

    {
      "free": {
        "connectionPool": {...},
        "threadPool": {...},
        "circuitBreaker": {...}
      }
    }


This endpoint reports:

- connection pool limits
- thread pool sizes
- circuit breaker states

This design ensures that **traffic spikes from lower tiers cannot impact higher-tier customers**, maintaining SLA guarantees in a multi-tenant SaaS environment.
------------------------------------------------------------------------

# Load Testing

Run the provided script:

    bash load-test.sh

The script: - Sends heavy traffic to `free` tier - Sends moderate
traffic to `pro` and `enterprise`

Expected behavior: - Free tier shows rate limiting - Pro and Enterprise
remain responsive

------------------------------------------------------------------------

# Verifying Requirements

After starting the system:

Health check

    curl http://localhost:8080/health

Fetch tenant data

    curl -H "X-Tenant-Tier: pro" http://localhost:8080/api/data

Metrics

    curl http://localhost:8080/metrics/bulkheads

------------------------------------------------------------------------

# Bulkhead Design

Each tenant tier has isolated resources:

  Tier         DB Pool Size
  ------------ --------------
  Free         5
  Pro          20
  Enterprise   50

This prevents lower-tier overload from impacting higher-tier customers.

------------------------------------------------------------------------

# Conclusion

This project demonstrates how SaaS platforms ensure reliability using:

-   Bulkhead isolation
-   Rate limiting
-   Circuit breakers
-   Observability

The system guarantees predictable performance for premium tenants even
under heavy load from free users.
