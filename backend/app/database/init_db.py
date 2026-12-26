
from app.database.base import Base
from app.database.session import engine

# Import all models so SQLAlchemy registers their tables.
from app import models


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")


if __name__ == "__main__":
    create_tables()


