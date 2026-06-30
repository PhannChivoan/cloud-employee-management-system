# Database engine, session, and base model
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv
import os

load_dotenv()

# Build DATABASE_URL from individual vars if present
_host = os.getenv("DB_HOST", "localhost")
_port = os.getenv("DB_PORT", "5432")
_name = os.getenv("DB_NAME")
_user = os.getenv("DB_USER", "postgres")
_pass = os.getenv("DB_PASSWORD", "")

if _name:
    DATABASE_URL = f"postgresql://{_user}:{_pass}@{_host}:{_port}/{_name}"
else:
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ems.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
