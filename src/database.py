import logging
from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import text
import redis.asyncio as aioredis
from config.settings import settings

logger = logging.getLogger("agent_waf.database")

Base = declarative_base()

# SQLAlchemy Async Engine
engine_kwargs = {"echo": False, "future": True}
if "sqlite" in settings.DATABASE_URL:
    engine_kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}

async_engine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Redis Client Handler with In-Memory fallback
_redis_client: Optional[aioredis.Redis] = None


async def get_redis_client() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        if settings.REDIS_URL:
            try:
                client = aioredis.from_url(
                    settings.REDIS_URL,
                    encoding="utf-8",
                    decode_responses=True,
                    socket_connect_timeout=2.0
                )
                await client.ping()
                _redis_client = client
                logger.info(f"Connected to Redis at {settings.REDIS_URL}")
            except Exception as e:
                logger.warning(
                    f"Failed to connect to real Redis ({e}). Falling back to in-memory fake Redis."
                )
                import fakeredis.aioredis
                _redis_client = fakeredis.aioredis.FakeRedis(decode_responses=True)
        else:
            logger.info("No REDIS_URL provided. Initializing in-memory fake Redis.")
            import fakeredis.aioredis
            _redis_client = fakeredis.aioredis.FakeRedis(decode_responses=True)
    return _redis_client


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    logger.info("Initializing database tables...")
    async with async_engine.begin() as conn:
        if "sqlite" in settings.DATABASE_URL:
            # Enable SQLite Write-Ahead Logging (WAL) for 10x-50x concurrent throughput & zero lock lag
            await conn.execute(text("PRAGMA journal_mode=WAL;"))
            await conn.execute(text("PRAGMA synchronous=NORMAL;"))
            await conn.execute(text("PRAGMA cache_size=-64000;")) # 64MB cache
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables initialized successfully with WAL optimization.")
