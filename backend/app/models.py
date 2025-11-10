"""Pydantic models and helper functions for GS500 app.

This module defines request and response schemas using Pydantic. It also
includes utilities for computing the next maintenance due date/kilometre
based on the last service event or initial odometer reading. The logic
implements the "lo que ocurra primero" rule: a task becomes due when
either the kilometre interval or the time interval is reached.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import List, Optional

from pydantic import BaseModel, Field, validator


class BikeBase(BaseModel):
    name: str = Field(..., example="Suzuki GS500")
    alias: Optional[str] = Field(None, example="MiMoto")
    year: Optional[int] = Field(None, example=2005)
    odometer: Optional[int] = Field(0, example=54000)
    photo_url: Optional[str] = None
    owner_id: Optional[str] = None


class BikeCreate(BikeBase):
    pass


class BikeUpdate(BaseModel):
    name: Optional[str]
    alias: Optional[str]
    year: Optional[int]
    odometer: Optional[int]
    photo_url: Optional[str]
    owner_id: Optional[str]


class Bike(BikeBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


class MaintenanceItemBase(BaseModel):
    bike_id: int
    name: str
    type: str = Field(
        ..., pattern="^[TIR]$", description="T=Apretar, I=Inspeccionar, R=Reemplazar"
    )
    interval_km: Optional[int] = Field(None, ge=1)
    interval_months: Optional[int] = Field(None, ge=1)
    system: Optional[str] = Field(None, example="Motor")
    active: Optional[bool] = Field(True)
    note: Optional[str] = None


class MaintenanceItemCreate(MaintenanceItemBase):
    pass


class MaintenanceItemUpdate(BaseModel):
    name: Optional[str]
    type: Optional[str] = Field(None, pattern="^[TIR]$")
    interval_km: Optional[int]
    interval_months: Optional[int]
    system: Optional[str]
    active: Optional[bool]
    note: Optional[str]


class MaintenanceItem(MaintenanceItemBase):
    id: int

    class Config:
        orm_mode = True


class ServiceEventBase(BaseModel):
    bike_id: int
    date: datetime = Field(..., description="Fecha del servicio")
    km: int = Field(..., ge=0, description="Lectura del cuentakilómetros en el servicio")
    cost: Optional[float] = Field(0.0)
    workshop: Optional[str] = None
    note: Optional[str] = None
    items_ids: List[int] = Field(..., description="Lista de IDs de items de mantenimiento atendidos")


class ServiceEventCreate(ServiceEventBase):
    pass


class ServiceEventUpdate(BaseModel):
    date: Optional[datetime]
    km: Optional[int]
    cost: Optional[float]
    workshop: Optional[str]
    note: Optional[str]
    items_ids: Optional[List[int]]


class ServiceEvent(ServiceEventBase):
    id: int

    class Config:
        orm_mode = True


class OdometerReadingBase(BaseModel):
    bike_id: int
    date: datetime
    km: int = Field(..., ge=0)


class OdometerReadingCreate(OdometerReadingBase):
    pass


class OdometerReading(OdometerReadingBase):
    id: int

    class Config:
        orm_mode = True


class Alert(BaseModel):
    item_id: int
    item_name: str
    status: str
    next_km: Optional[int]
    next_date: Optional[datetime]
    km_remaining: Optional[int]
    days_remaining: Optional[int]
    last_service_km: int
    last_service_date: datetime
    interval_km: Optional[int]
    interval_months: Optional[int]


def add_months(start_date: datetime, months: int) -> datetime:
    """Add a number of months to a datetime, rolling over years as needed.

    This helper avoids relying on external libraries like dateutil. It
    calculates the target year and month manually and adjusts the day
    appropriately if it would fall outside the valid range for the new
    month.
    """
    year = start_date.year + (start_date.month - 1 + months) // 12
    month = (start_date.month - 1 + months) % 12 + 1
    day = start_date.day
    # Determine the last day of the target month
    from calendar import monthrange
    last_day = monthrange(year, month)[1]
    if day > last_day:
        day = last_day
    return start_date.replace(year=year, month=month, day=day)
