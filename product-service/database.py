# database.py
# This module sets up the asynchronous database connection and session management using SQLAlchemy.
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine # Importing necessary components for asynchronous database operations
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv
import os
load_dotenv() # Load environment variables from .env file
DATA_BASE_URL = os.getenv("DATABASE_URL")

# Create asunc engine (the actual connection pool)
engine = create_async_engine(DATA_BASE_URL,pool_size=10,max_overflow=20,echo=False) # Configure the connection pool with a maximum of 10 connections and allow up to 20 additional connections if needed

# session Factory (each request will get its own session)

AsyncSessionLocal = sessionmaker(engine,class_=AsyncSession,expire_on_commit=False) # Create a session factory that will generate asynchronous sessions for database interactions

# Base class for declarative models
class Base(DeclarativeBase):
    pass

# dependency used in routes to get db session
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session # Yield the session to be used in route handlers, ensuring proper cleanup after use
            await session.commit() # Commit any changes made during the session to the database
        except Exception as e:
            await session.rollback() # Rollback any changes if an error occurs
            raise e # Re-raise the exception
