
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import declarative_base, sessionmaker


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DB_PATH = os.path.join(BASE_DIR, "khetse_demo.db")
DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    database_url = make_url(DATABASE_URL)
else:
    database_url = URL.create("sqlite", database=DB_PATH)

if database_url.get_backend_name() == "sqlite":
    db_location = database_url.database
    if db_location and db_location != ":memory:" and not os.path.isabs(db_location):
        database_url = database_url.set(database=os.path.join(BASE_DIR, db_location))
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(database_url)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate_product_columns():
    columns = {column["name"] for column in inspect(engine).get_columns("products")}
    with engine.begin() as connection:
        if "category" not in columns:
            connection.execute(text(
                "ALTER TABLE products ADD COLUMN category VARCHAR(30) NOT NULL DEFAULT 'Vegetables'"
            ))
        if "quality" not in columns:
            connection.execute(text(
                "ALTER TABLE products ADD COLUMN quality VARCHAR(100) NOT NULL DEFAULT 'Fresh quality'"
            ))


def migrate_order_columns():
    columns = {column["name"] for column in inspect(engine).get_columns("orders")}
    if "payment_intent_id" not in columns:
        column_type = "INTEGER" if engine.dialect.name == "sqlite" else "INT"
        with engine.begin() as connection:
            connection.execute(text(
                f"ALTER TABLE orders ADD COLUMN payment_intent_id {column_type}"
            ))
