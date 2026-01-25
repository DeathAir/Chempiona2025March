from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker, declarative_base

db_name = 'vendingmachines'
db_user = 'postgres'
db_password = 'postgres'
db_host = 'localhost'
db_port = 5432


Base = declarative_base()

DATABASE_URL = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?client_encoding=utf8"

engine = create_engine(DATABASE_URL,
                       echo=True,
                       pool_pre_ping=True)

session_sinc = sessionmaker(bind=engine)


def get_db():
    db = session_sinc()
    try:
        yield db
    finally:
        db.close()