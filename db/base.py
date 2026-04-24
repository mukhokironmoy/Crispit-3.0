"""
db/base.py
SQLAlchemy engine and session factory for Crispit
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from pathlib import Path

# Creating the engine with SQLite database
DATABASE_URL = "sqlite:///crispit.db"
engine = create_engine(DATABASE_URL, echo=False)

# Defining the declarative base
Base = declarative_base()

# Create session factory
SessionLocal = sessionmaker(bind=engine)
