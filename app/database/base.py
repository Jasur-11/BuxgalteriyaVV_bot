from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

class Base(DeclarativeBase):
    pass

# Render va Neon uchun SSL ulanishini qo'shamiz.
# pool_pre_ping: uzoq vaqt bo'sh turganidan keyin o'lik ulanishni
# avtomatik tarzda yangilaydi (Neon idle holatidan keyin muhim).
engine = create_async_engine(
    settings.async_database_url,
    echo=False,
    connect_args={"ssl": True},
    pool_pre_ping=True,
    pool_recycle=180,
    pool_size=5,
    max_overflow=5,
)

async_session = async_sessionmaker(engine, expire_on_commit=False)

async def init_db():
    from app.database import models  # noqa: F401
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session
