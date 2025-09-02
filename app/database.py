from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings


# Connect to the database
DATABASE_URL = f"mysql+pymysql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}?charset=utf8mb4"

engine = create_engine(DATABASE_URL, echo=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def db_conn():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
