import csv
import os

from datetime import datetime, timezone
from typing import Literal

from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
)

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import JSON, create_engine, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
)

from .batch import clean_csv
from .services import process


# Database setup

class Base(DeclarativeBase):
    pass


class Record(Base):
    """Stores processed address records."""

    __tablename__ = "address_records"

    id: Mapped[int] = mapped_column(primary_key=True)

    result: Mapped[dict] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


database_url = os.getenv(
    "DATABASE_URL",
    "sqlite:///addresses.db",
)

engine = create_engine(database_url)

Base.metadata.create_all(engine)


# FastAPI application

app = FastAPI(title="Address Cleaner")


# Request validation

class NormalizeRequest(BaseModel):
    address: str = Field(max_length=300)

    method: Literal["rules", "ai"] = "rules"

    city: str | None = Field(
        default=None,
        max_length=100,
    )

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Address cannot be blank")

        return value


# Helper functions

def format_record(record: Record) -> dict:
    """Convert a database record into an API response."""

    return {
        "id": record.id,
        "created_at": record.created_at,
        **record.result,
    }


# API endpoints

@app.get("/api/health")
def health():
    """Check whether the application is running."""

    return {"status": "ok"}


@app.post("/api/addresses/normalize", status_code=201)
def create_address(body: NormalizeRequest):
    """Normalize an address and save the result."""

    result = process(
        body.address,
        body.method,
        body.city,
    )

    with Session(engine) as db:
        record = Record(result=result)

        db.add(record)
        db.commit()
        db.refresh(record)

        return format_record(record)


@app.get("/api/addresses/{address_id}")
def get_address(address_id: int):
    """Retrieve a previously processed address."""

    with Session(engine) as db:
        record = db.get(Record, address_id)

        if record is None:
            raise HTTPException(
                status_code=404,
                detail="Address not found",
            )

        return format_record(record)


@app.get("/api/history")
def get_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """Retrieve address processing history."""

    with Session(engine) as db:
        query = (
            select(Record)
            .order_by(Record.id.desc())
            .limit(limit)
            .offset(offset)
        )

        records = db.scalars(query)

        return [
            format_record(record)
            for record in records
        ]


@app.post("/api/batches/clean")
def clean_batch(
    file: UploadFile = File(...),
    column: str = Form(default="address"),
):
    """Clean addresses from an uploaded CSV file."""

    file_data = file.file.read(1_000_001)

    if len(file_data) > 1_000_000:
        raise HTTPException(
            status_code=413,
            detail="File is larger than 1 MB",
        )

    try:
        cleaned_csv = clean_csv(file_data, column)

    except (ValueError, csv.Error) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    return Response(
        content=cleaned_csv,
        media_type="text/csv",
    )