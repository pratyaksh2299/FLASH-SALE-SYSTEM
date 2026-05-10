from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker,DeclarativeBase
import os
from dotenv import load_dotenv
load_dotenv()

# primary database URL for write operations
DATABASE_URL = os.getenv("POSTGRES_URL",
      "postgresql+asyncpg://flashuser:flashpass@localhost:5432/flashsale"                   
                         )


#reading database URL for read operations (if using read replicas)
READ_DATABASE_URL = os.getenv("POSTGRES_READ_URL",
      "postgresql+asyncpg://flashuser:flashpass@localhost:5433/flashsale"                   
                         )

engine = create_async_engine(DATABASE_URL,pool_size=10,max_overflow=20,echo=False)

read_engine = create_async_engine(
    READ_DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    echo=False,
)

# This file sets up the database connection and session management.
AsyncSessionLocal = sessionmaker(
    engine,class_=AsyncSession,expire_on_commit=False
)

ReadAsyncSessionLocal = sessionmaker(
    read_engine,class_=AsyncSession,expire_on_commit=False  
)

class Base(DeclarativeBase):
    pass

# Use for : GET endpoints and read operations
async def get_read_db():
    async with ReadAsyncSessionLocal() as session:
        yield session

# Use for : POST, PUT, DELETE endpoints and write operations
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session