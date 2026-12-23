
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.database.session import get_db


router = APIRouter()


@router.get("/database/health")
async def database_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))

    dialect = db.get_bind().dialect.name

    database_name = {
        "postgresql": "PostgreSQL",
        "sqlite": "SQLite",
    }.get(dialect, dialect.capitalize())

    return {
        "status": "connected",
        "database": database_name,
        "message": "Database connection is healthy."
    }
