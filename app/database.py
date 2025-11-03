from sqlmodel import SQLModel, create_engine, Session
import os
from dotenv import load_dotenv

load_dotenv()

# ✅ Load the PostgreSQL connection URL from .env
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not set in .env file")

# ✅ Create PostgreSQL engine
engine = create_engine(DATABASE_URL, echo=True)

# ✅ Function to create all tables
def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

# ✅ Function to provide a database session
def get_session():
    with Session(engine) as session:
        yield session

