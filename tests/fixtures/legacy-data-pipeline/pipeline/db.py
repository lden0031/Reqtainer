import os
import sqlalchemy


def get_connection():
    db_url = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/db")
    engine = sqlalchemy.create_engine(db_url)
    return engine.connect()