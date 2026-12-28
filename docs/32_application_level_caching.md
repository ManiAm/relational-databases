# Application-Level Caching

[Optimizing Database Performance](30_database_performance.md) introduced caching as a key optimization technique and distinguished between database-level caching (managed internally by the database engine) and application-level caching (managed by the application). This chapter focuses on application-level caching — storing frequently accessed data, query results, or computed values outside the database engine so that applications can serve repeated requests without querying the database again.

## Why Cache Database Queries?

Database queries may involve SQL parsing, query planning, data retrieval, and network transfer. An in-memory cache can often return frequently accessed data with significantly lower latency.

When the application checks the cache, the result is either a **cache hit** (the requested data is found in the cache) or a **cache miss** (the data is not in the cache, so the application must query the database). The **cache hit rate** — the proportion of requests served from the cache — is a key measure of caching effectiveness:

**Cache hit rate** = hits ÷ (hits + misses) × 100%

As an illustrative example, if a database query takes 20–50 ms and a cache hit takes around 1 ms, caching provides a 20–50× speedup for cached reads. Actual performance varies with query complexity, indexing, dataset size, and network distance — a simple indexed lookup may complete in under 1 ms, while a complex join could take hundreds of milliseconds. For read-heavy applications serving thousands or millions of requests, even modest per-request savings compound into a significant reduction in overall database load.

> **Note:** The 20–50× speedup above applies to individual cache hits. Overall read performance also depends on the cache hit rate. A simplified formula for average read latency is: T_avg = T_cache + (1 − H) × T_db, where H is the hit rate as a fraction. For example, with a 50 ms database query, 1 ms cache lookup, and 90% hit rate, the average read latency is 1 + (0.1 × 50) = 6 ms — an overall 8× speedup rather than 50×.

| Benefit                       | Explanation                                                                                        |
| ----------------------------- | -------------------------------------------------------------------------------------------------- |
| **Lower read latency**        | Cache hits are served without querying the database                                                |
| **Reduced database load**     | Fewer queries reach the database, freeing it to handle writes and other critical operations         |
| **Deferred scaling**          | Offloading reads to a cache delays the need for database replicas or more expensive hardware        |

Caching is not free — it adds a component to manage, introduces the possibility of stale data, and requires invalidation logic. The rest of this chapter covers what to cache, how caching works, and the trade-offs involved.

## What to Cache

Not all data benefits from caching. Caching data that changes on every request adds overhead (the cache lookup) and complexity (invalidation logic) without reducing database load.

| Good caching candidates                           | Poor caching candidates                           |
| ------------------------------------------------- | ------------------------------------------------- |
| Data read frequently and updated infrequently     | Data that changes frequently and is rarely read   |
| Expensive queries (complex joins, aggregations)   | Inexpensive queries that execute infrequently     |
| Frequently repeated primary-key lookups at high volume | Data requiring strong real-time consistency    |
| Reference data (categories, feature flags, config) | Large result sets that exceed practical cache size |
| Results of slow third-party API calls              | Results unlikely to be reused before expiration   |

> **Note:** Even inexpensive queries (such as primary-key lookups) can benefit from caching when their request frequency is sufficiently high — for example, a user profile retrieved thousands of times per second.

**General guideline:** Profile your system first to identify the hot paths — the queries that account for the most database load or the highest latency. Cache those selectively rather than attempting to cache everything.

> **Tip:** Monitor your cache hit rate. A high hit rate (e.g., above 90%) generally indicates that caching is effective. However, the right threshold depends on the workload — a lower hit rate may still provide significant benefits if the avoided queries are particularly expensive. Monitor database load and end-to-end latency alongside hit rate to get the full picture.

## Cache Location: In-Process vs. External

An **in-process cache** is a data structure inside the application process — fast and simple, but **local to a single process**. Different application instances maintain separate caches and cannot share cached data. For applications running multiple instances, an **external cache** provides a shared caching layer accessible to all of them.

| | In-process cache | External cache |
| --- | --- | --- |
| **What it is** | A data structure inside the application process (e.g., a Python dictionary or `functools.lru_cache`) | A separate service running outside the application (e.g., [Redis](https://redis.io/) or [Memcached](https://memcached.org/)) |
| **Shared across instances** | No — each process has its own copy | Yes — all application instances read from and write to the same cache |
| **Latency** | Very low (local memory access) | Requires network communication |
| **Invalidation** | Must be coordinated across processes | Can be centralized in the shared cache |
| **Memory duplication** | Each process may cache the same data | Shared entries avoid duplication |
| **Survives application process restart** | No | Yes (the cache service remains running) |
| **Typical use** | Single-process applications, small datasets, or as a local fallback | Multi-instance deployments where instances need a shared view of cached data |

Choose based on the deployment model — start with an in-process cache for simplicity; adopt an external cache when multiple application instances need shared state.

> **Note:** Applications can combine both locations into a **multilevel cache** — checking a fast in-process cache (L1) first, then an external cache (L2), and finally the database. This is common in distributed applications, although it introduces additional invalidation complexity since both cache layers must be kept consistent.

<img src="../pics/combining.png" alt="Multilevel cache: in-process (L1), external (L2), and database" width="250">

## Read Caching Patterns

Two patterns handle how an application reads data through a cache:

| Pattern                        | How it works |
| ------------------------------ | ------------ |
| **Cache-aside** (lazy loading) | The application checks the cache and, on a miss, queries the database and stores the result |
| **Read-through**               | The cache itself fetches from the database on a miss — the application only talks to the cache |

Cache-aside is the more widely used pattern — it requires no special cache infrastructure, keeps the caching logic explicit in application code, and works well for **read-heavy workloads where data changes infrequently**. The application has full control over what gets cached and when, and because the cache is populated lazily (only on a miss), data that is never requested does not occupy cache memory. The rest of this chapter focuses on cache-aside.

### Cache-Aside

The application manages both the cache and the database explicitly:

1. **Read request arrives** — the application checks the cache first.
2. **Cache hit** — the data is found in the cache and returned immediately. The database is not contacted.
3. **Cache miss** — the data is not in the cache. The application queries the database, stores the result in the cache (typically with a TTL — time-to-live), and returns the result.

<img src="../pics/cache-aside-pattern.png" alt="Cache-aside pattern: check cache, on miss query database and store result" width="800">

The cache in this diagram can be either an in-process cache or an external cache — the pattern works the same way with both. The following examples demonstrate each.

### In-Process Example

The simplest form of cache-aside uses an in-process cache — a data structure inside the application process. Here, a Python dictionary serves as the cache:

```python
_user_cache = {}

def get_user(user_id):
    cache_key = f"user:{user_id}"

    # 1. Check the cache
    if cache_key in _user_cache:
        return _user_cache[cache_key]  # Cache hit

    # 2. Cache miss — query the database
    row = db.execute(
        "SELECT id, name, email FROM users WHERE id = %s",
        (user_id,)
    ).fetchone()

    if row is None:
        return None

    user = {"id": row[0], "name": row[1], "email": row[2]}

    # 3. Store in the cache
    _user_cache[cache_key] = user

    return user
```

> **Note:** A plain dictionary has no size limit, TTL, or eviction policy — it will grow until the process runs out of memory. For bounded in-process caching with automatic LRU (Least Recently Used) eviction, Python's `functools.lru_cache` decorator is a common alternative — though it does not support TTL expiration or individual-key invalidation. For TTL support, consider libraries like `cachetools.TTLCache`.

### External Example (Redis)

Here is the same cache-aside pattern using Redis as an external cache. Redis is shared across all application instances and supports TTL and per-key invalidation:

> **Note:** For a hands-on Redis guide, see [redis](https://github.com/ManiAm/redis-database).

```python
import redis
import json

cache = redis.Redis(host="localhost", port=6379)

def get_user(user_id):
    cache_key = f"user:{user_id}"

    # 1. Check the cache
    cached = cache.get(cache_key)
    if cached is not None:
        return json.loads(cached)  # Cache hit

    # 2. Cache miss — query the database
    row = db.execute(
        "SELECT id, name, email FROM users WHERE id = %s",
        (user_id,)
    ).fetchone()

    if row is None:
        return None

    user = {"id": row[0], "name": row[1], "email": row[2]}

    # 3. Store in the cache with a 5-minute TTL (ex = expire after 300 seconds)
    cache.set(cache_key, json.dumps(user), ex=300)

    return user
```

> **Note:** In these examples, `db` represents an existing database connection (e.g., a [Psycopg](https://www.psycopg.org/) connection to PostgreSQL) and `localhost` is used for local development — in a multi-instance deployment, all instances must connect to the same shared Redis service. A production implementation would also include error handling, connection pooling for both Redis and the database, and structured serialization.

## Write Caching Patterns

Three patterns handle how an application writes data in relation to the cache:

- **Write-through** — The application writes to the cache, and the cache synchronously writes to the database before acknowledging success. Data in the cache is always up to date, but every write pays the latency of both the cache and the database.

- **Write-back (write-behind)** — The application writes to the cache, and the cache persists to the database asynchronously (in the background). This is faster for writes, but risks data loss if the cache fails before the data reaches the database.

- **Write-around** — The application writes directly to the database, bypassing the cache entirely. Existing cache entries are invalidated so stale data is not served. The cache is repopulated on the next read (via cache-aside or read-through).

> **Note:** Write-through and write-back require a cache abstraction layer that handles database writes automatically. Standard Redis and Memcached do not provide this — the application or an intermediary library must implement it.

<img src="../pics/write-pattern.png" alt="Write caching patterns: write-through, write-back, and write-around" width="800">

Read and write patterns can be combined. For example, an application can use cache-aside for reads and write-around for writes (writing directly to the database followed by cache invalidation).

## Cache Entry Removal

Cache entries do not persist forever. There are three distinct mechanisms for removing them:

| Mechanism          | Trigger                              | Purpose                                                                    |
| ------------------ | ------------------------------------ | -------------------------------------------------------------------------- |
| **Expiration**     | A TTL (time-to-live) elapses         | Automatically removes entries after a fixed duration, limiting how long stale data can be served |
| **Invalidation**   | The underlying data changes          | The application explicitly removes or updates entries to keep the cache consistent with the database |
| **Eviction**       | The cache reaches its memory limit   | Removes entries according to a policy (e.g., LRU — least recently used) to make room for new ones |

Expiration and invalidation directly address cache freshness — expiration is time-based and automatic, while invalidation is application-driven and requires deliberate logic in the code. Eviction is purely about capacity management and is handled by the cache service's configuration. The next two sections cover expiration and invalidation in detail.

### Expiration (TTL)

A TTL (time-to-live) determines how long a cache entry remains eligible to be served. Once the TTL elapses, subsequent cache lookups treat the entry as missing, causing the application to fetch fresh data from the database.

> **Note:** Redis does not necessarily remove an expired key the instant its TTL elapses. It uses **passive expiration** (detecting the key is expired when it is accessed) and **active expiration** (periodically scanning for and removing expired keys). An expired key may briefly occupy memory, but reads will treat it as a miss.

```python
# Cache the result for 5 minutes
cache.set(cache_key, json.dumps(user), ex=300)
```

Short TTLs (seconds to a few minutes) keep data relatively fresh at the cost of more cache misses. Long TTLs (hours or more) reduce database load but increase the window of staleness. The right TTL depends on how fresh the data needs to be.

### Invalidation

When the application writes to the database, it also deletes or updates the corresponding cache entry. This is the **write-around** pattern — the write bypasses the cache, and the entry is invalidated so the next read fetches fresh data:

```python
def update_user_email(user_id, new_email):
    db.execute(
        "UPDATE users SET email = %s WHERE id = %s",
        (new_email, user_id)
    )
    db.commit()

    # Invalidate the cached copy
    cache.delete(f"user:{user_id}")
```

Normally, the next read for this user triggers a cache miss and loads the updated data. Explicit invalidation reduces the window of staleness, but it does not guarantee strong consistency. Several challenges can cause stale data to persist despite invalidation:

**Race conditions between readers and writers:**

1. Reader A experiences a cache miss and reads the **old** value from the database.
2. Writer B updates the database and deletes the cache entry.
3. Reader A stores the **old** value in the cache.

The cache now holds stale data despite the invalidation.

<img src="../pics/race-cache.png" alt="segment" width="500">

**Missed invalidation paths:** Every code path that modifies the data must include the corresponding cache invalidation — a missed path results in stale data. If the application caches query results rather than individual objects, a single database update may require invalidating multiple cache keys.

**Infrastructure failures:** If the database transaction commits successfully but the application crashes or the cache becomes unreachable before the invalidation executes, the stale cache entry persists until its TTL expires or a subsequent successful invalidation removes it.

> **Tip:** Combining expiration and invalidation is the most practical default. Invalidate explicitly on writes to reduce staleness, and set a TTL as a safety net so that even if an invalidation is missed or a race condition occurs, the stale entry eventually expires. This approach works well when some temporary staleness is acceptable.

> **Note:** For systems requiring more reliable invalidation, patterns such as a **transactional outbox** or **Change Data Capture (CDC)** can propagate invalidations based on committed database changes rather than application-level logic. These are advanced techniques beyond the scope of this chapter.

## Common Caching Problems

Four problems come up frequently in caching. Each involves a different way the cache fails to protect the database:

| Problem               | What happens                                                                      |
| --------------------- | --------------------------------------------------------------------------------- |
| **Cache penetration** | Requests for nonexistent data repeatedly bypass the cache and reach the database  |
| **Cache stampede**    | Many requests attempt to regenerate the same missing popular entry simultaneously |
| **Cache avalanche**   | Many entries expire at once, flooding the database with cache misses              |
| **Cache outage**      | The cache service becomes unavailable, forcing all requests to fall back to the database |

### Cache Penetration

**Cache penetration** occurs when repeated requests for data that does not exist in the database continuously bypass the cache and hit the database. Since no row is found, nothing is cached, and every request results in a database query. This can happen naturally (e.g., users requesting deleted resources) or through malicious activity (e.g., probing for nonexistent IDs).

**Mitigation strategies:**

| Strategy               | How it works                                                                                   |
| ---------------------- | ---------------------------------------------------------------------------------------------- |
| **Negative caching**   | Cache a "not found" marker with a short TTL so subsequent requests for the same nonexistent key are served from the cache |
| **Bloom filter**       | Maintain a probabilistic representation of existing keys that can determine a key is definitely absent or possibly present (false positives are possible, but false negatives are not). Requests for definitely absent keys are rejected without querying the database. Requires synchronization when new records are created. |
| **Input validation**   | Reject clearly invalid requests (e.g., malformed IDs) before they reach the cache or database  |
| **Rate limiting**      | Limit excessive requests from individual clients to reduce the impact of probing attacks        |

Negative caching is the most common approach and addresses repeated requests for the same nonexistent key:

```python
cached = cache.get(cache_key)
if cached == b"__NOT_FOUND__":
    return None                   # Cached negative result
if cached is not None:
    return json.loads(cached)

row = db.execute(...).fetchone()
if row is None:
    cache.set(cache_key, "__NOT_FOUND__", ex=60)  # Cache the miss for 60 seconds
    return None
```

> **Note:** Negative caching is less effective when requests target many *different* nonexistent keys, as each new key still results in a database query and a separate cache entry. Bloom filters or input validation can help mitigate this pattern. Also, if a previously nonexistent resource is later created, the negative cache entry should be invalidated to avoid returning a stale "not found" response.

### Cache Stampede

A **cache stampede** (also called **thundering herd**) occurs when many concurrent requests experience a cache miss for the same popular key and independently attempt to regenerate the cached data, causing a sudden spike in database load. This commonly happens when a popular cache entry expires, is evicted, or is invalidated.

```text
TTL expires
     │
     ▼
Request A ──miss──▶ Database
Request B ──miss──▶ Database     ← simultaneous load spike
Request C ──miss──▶ Database
Request D ──miss──▶ Database
```

For a heavily accessed cache key, this burst can be large enough to overwhelm the database or cause cascading slowdowns across the system.

**Prevention strategies:**

| Strategy                    | How it works                                                                                   |
| --------------------------- | ---------------------------------------------------------------------------------------------- |
| **Lock-based regeneration (request coalescing)** | Only the first request that encounters a miss acquires a lock and regenerates the entry. Other requests wait for the lock to be released, then recheck the cache. In a multi-instance deployment, this requires a distributed lock (e.g., a Redis lock). |
| **Early recomputation**     | A background task refreshes the cache entry *before* it expires (e.g., at 80% of the TTL). The entry is never actually missing, provided the refresh completes before the TTL elapses. |
| **Staggered TTLs**          | Add a small random offset to each entry's TTL (e.g., 300 ± 30 seconds) so that *different* keys do not all expire at the same instant. This spreads expiration across keys but does not prevent simultaneous misses for a single highly accessed key. |

> **Note:** When using lock-based regeneration with Redis: use per-key locks (not a single global lock), recheck the cache after acquiring the lock, set a lock expiration to prevent indefinite blocking, and release the lock only if the caller still owns it. A lock can expire before regeneration finishes, so locking does not unconditionally guarantee single regeneration. Other coordination approaches include dedicated refresh workers or shared request queues.

```python
import random

base_ttl = 300
jitter = random.randint(-30, 30)
cache.set(cache_key, json.dumps(user), ex=base_ttl + jitter)
```

### Cache Avalanche

A **cache avalanche** occurs when a large number of cache entries expire at the same time, causing a sudden flood of cache misses that overwhelm the database. This typically happens when many entries are created together and share the same TTL, so they all expire at the same instant.

Cache avalanche differs from a cache stampede in scope: a stampede involves a single popular key, while an avalanche involves many keys simultaneously.

**Prevention strategies:**

| Strategy                              | How it works                                                                                     |
| ------------------------------------- | ------------------------------------------------------------------------------------------------ |
| **Staggered TTLs**                    | Add a small random offset to each entry's TTL so that different keys do not all expire at the same instant (described in [Cache Stampede](#cache-stampede)). |
| **Cache warming**                     | At application startup, gradually prepopulate frequently accessed cache entries rather than allowing a sudden burst of cache misses to hit the database all at once. |

### Cache Outage

A **cache outage** occurs when the cache service itself (e.g., Redis) becomes unavailable. All requests that would normally be served from the cache fall back to the database, potentially overwhelming it. Applications that do not handle cache connection errors gracefully may instead throw exceptions and fail entirely.

> **Note:** A cache outage can also trigger a [cache avalanche](#cache-avalanche) — when the cache comes back online, the empty cache causes a flood of misses similar to mass expiration.

**Resilience strategies:**

| Strategy                              | How it works                                                                                     |
| ------------------------------------- | ------------------------------------------------------------------------------------------------ |
| **In-process fallback cache**         | A small local cache (e.g., an LRU dictionary in the application process) absorbs some reads while the external cache is down. Limited by process memory and not shared across instances. |
| **Circuit breaker**                   | Detect repeated cache failures and temporarily stop attempting cache reads (similar to an electrical circuit breaker that trips to prevent damage), reducing wasted timeouts. Fall back to the database directly (or return a default/stale response). |
| **Rate limiting and load shedding**   | Limit the number of fallback requests reaching the database to prevent overload during a cache outage. |
| **Graceful degradation**              | Serve slightly stale data or reduced functionality instead of failing entirely. Restore full behavior once the cache recovers. |
| **Cache warming**                     | After recovery, gradually repopulate frequently accessed cache entries rather than allowing a sudden burst of cache misses (described in [Cache Avalanche](#cache-avalanche)). |

> **Note:** Redis offers several features that improve durability and availability, each serving a different purpose:
>
> | Feature           | Purpose                                                              |
> | ----------------- | -------------------------------------------------------------------- |
> | **RDB snapshots** | Periodic point-in-time disk snapshots for data recovery              |
> | **AOF**           | Append-Only File log that records write operations for recovery      |
> | **Replication**   | Maintains copies of the dataset on replica nodes                     |
> | **Sentinel**      | Monitors Redis instances and provides automatic failover             |
> | **Cluster**       | Horizontal sharding with built-in replication and failover           |
>
> Persistence (RDB, AOF) primarily supports **data recovery**. Replication and automatic failover (Sentinel, Cluster) primarily support **high availability**. For critical production workloads, a replicated Redis setup with automatic failover is recommended.

---

[← Previous: Indexing](31_indexing.md) | [Next: Partitioning →](33_partitioning.md)
