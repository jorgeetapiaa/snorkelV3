import os
import time
import psycopg
import redis

PG_DSN = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@postgres:5432/postgres")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")


def wait_for_postgres(timeout=20):
    start = time.time()
    while time.time() - start < timeout:
        try:
            with psycopg.connect(PG_DSN) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                    cur.fetchone()
                    return True
        except Exception:
            time.sleep(1)
    return False


def wait_for_redis(timeout=20):
    start = time.time()
    r = redis.from_url(REDIS_URL)
    while time.time() - start < timeout:
        try:
            r.ping()
            return True
        except Exception:
            time.sleep(1)
    return False


def main():
    assert wait_for_postgres(), "Postgres not reachable"
    assert wait_for_redis(), "Redis not reachable"
    r = redis.from_url(REDIS_URL)
    r.set("health", "ok", ex=10)
    assert r.get("health").decode() == "ok"
    print("Connectivity OK")

if __name__ == "__main__":
    main()
