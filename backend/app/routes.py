"""API routes for the GS500 maintenance tracker.

This module registers all endpoints for the FastAPI application. It
includes CRUD operations for bikes, maintenance items, service events,
and odometer readings. It also provides an `/alerts` endpoint that
calculates upcoming and overdue maintenance tasks based on both
kilometre and time intervals.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List

from fastapi import APIRouter, HTTPException

from . import db
from .models import (
    Alert,
    Bike,
    BikeCreate,
    BikeUpdate,
    MaintenanceItem,
    MaintenanceItemCreate,
    MaintenanceItemUpdate,
    ServiceEvent,
    ServiceEventCreate,
    ServiceEventUpdate,
    OdometerReading,
    OdometerReadingCreate,
    add_months,
)

router = APIRouter()


########## Bike Endpoints ##########


@router.post("/bikes", response_model=Bike)
def create_bike(bike: BikeCreate) -> Bike:
    now = datetime.utcnow().isoformat()
    bike_id = db.execute(
        "INSERT INTO bikes (name, alias, year, odometer, photo_url, created_at, owner_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            bike.name,
            bike.alias,
            bike.year,
            bike.odometer or 0,
            bike.photo_url,
            now,
            bike.owner_id,
        ),
    )
    row = db.fetch_one("SELECT * FROM bikes WHERE id = ?", (bike_id,))
    return Bike(**row)  # type: ignore[arg-type]


@router.get("/bikes", response_model=List[Bike])
def list_bikes() -> List[Bike]:
    rows = db.fetch_all("SELECT * FROM bikes ORDER BY id")
    return [Bike(**r) for r in rows]  # type: ignore[list-item]


@router.get("/bikes/{bike_id}", response_model=Bike)
def get_bike(bike_id: int) -> Bike:
    row = db.fetch_one("SELECT * FROM bikes WHERE id = ?", (bike_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Bike not found")
    return Bike(**row)  # type: ignore[arg-type]


@router.put("/bikes/{bike_id}", response_model=Bike)
def update_bike(bike_id: int, updates: BikeUpdate) -> Bike:
    row = db.fetch_one("SELECT * FROM bikes WHERE id = ?", (bike_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Bike not found")
    update_data = updates.dict(exclude_unset=True)
    if update_data:
        sets = ", ".join(f"{k} = ?" for k in update_data.keys())
        params = list(update_data.values()) + [bike_id]
        db.execute(f"UPDATE bikes SET {sets} WHERE id = ?", tuple(params))
    row = db.fetch_one("SELECT * FROM bikes WHERE id = ?", (bike_id,))
    return Bike(**row)  # type: ignore[arg-type]


@router.delete("/bikes/{bike_id}")
def delete_bike(bike_id: int) -> Dict[str, str]:
    row = db.fetch_one("SELECT * FROM bikes WHERE id = ?", (bike_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Bike not found")
    db.execute("DELETE FROM bikes WHERE id = ?", (bike_id,))
    return {"detail": "Bike deleted"}


########## Maintenance Item Endpoints ##########


@router.post("/items", response_model=MaintenanceItem)
def create_item(item: MaintenanceItemCreate) -> MaintenanceItem:
    item_id = db.execute(
        "INSERT INTO maintenance_items (bike_id, name, type, interval_km, interval_months, system, active, note)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            item.bike_id,
            item.name,
            item.type,
            item.interval_km,
            item.interval_months,
            item.system,
            1 if item.active else 0,
            item.note,
        ),
    )
    row = db.fetch_one("SELECT * FROM maintenance_items WHERE id = ?", (item_id,))
    return MaintenanceItem(**row)  # type: ignore[arg-type]


@router.get("/items/{item_id}", response_model=MaintenanceItem)
def get_item(item_id: int) -> MaintenanceItem:
    row = db.fetch_one("SELECT * FROM maintenance_items WHERE id = ?", (item_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    return MaintenanceItem(**row)  # type: ignore[arg-type]


@router.get("/items", response_model=List[MaintenanceItem])
def list_items(bike_id: Optional[int] = None, active: Optional[bool] = None) -> List[MaintenanceItem]:
    query = "SELECT * FROM maintenance_items"
    params: List[Any] = []
    clauses = []
    if bike_id is not None:
        clauses.append("bike_id = ?")
        params.append(bike_id)
    if active is not None:
        clauses.append("active = ?")
        params.append(1 if active else 0)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id"
    rows = db.fetch_all(query, tuple(params))
    return [MaintenanceItem(**r) for r in rows]  # type: ignore[list-item]


@router.put("/items/{item_id}", response_model=MaintenanceItem)
def update_item(item_id: int, updates: MaintenanceItemUpdate) -> MaintenanceItem:
    row = db.fetch_one("SELECT * FROM maintenance_items WHERE id = ?", (item_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    update_data = updates.dict(exclude_unset=True)
    if update_data:
        sets = ", ".join(f"{k} = ?" for k in update_data.keys())
        params = list(update_data.values()) + [item_id]
        db.execute(f"UPDATE maintenance_items SET {sets} WHERE id = ?", tuple(params))
    row = db.fetch_one("SELECT * FROM maintenance_items WHERE id = ?", (item_id,))
    return MaintenanceItem(**row)  # type: ignore[arg-type]


@router.delete("/items/{item_id}")
def delete_item(item_id: int) -> Dict[str, str]:
    row = db.fetch_one("SELECT * FROM maintenance_items WHERE id = ?", (item_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    db.execute("DELETE FROM maintenance_items WHERE id = ?", (item_id,))
    return {"detail": "Item deleted"}


########## Service Event Endpoints ##########


@router.post("/events", response_model=ServiceEvent)
def create_service(event: ServiceEventCreate) -> ServiceEvent:
    # ensure bike exists
    bike = db.fetch_one("SELECT * FROM bikes WHERE id = ?", (event.bike_id,))
    if not bike:
        raise HTTPException(status_code=404, detail="Bike not found")
    # insert event
    event_id = db.execute(
        "INSERT INTO service_events (bike_id, date, km, cost, workshop, note)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (
            event.bike_id,
            event.date.isoformat(),
            event.km,
            event.cost,
            event.workshop,
            event.note,
        ),
    )
    # link items
    for item_id in event.items_ids:
        db.execute(
            "INSERT INTO service_event_items (event_id, item_id) VALUES (?, ?)",
            (event_id, item_id),
        )
    row = db.fetch_one("SELECT * FROM service_events WHERE id = ?", (event_id,))
    return ServiceEvent(**row, items_ids=event.items_ids)  # type: ignore[arg-type]


@router.get("/events/{event_id}", response_model=ServiceEvent)
def get_service(event_id: int) -> ServiceEvent:
    row = db.fetch_one("SELECT * FROM service_events WHERE id = ?", (event_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Service not found")
    # fetch associated items
    items = db.fetch_all(
        "SELECT item_id FROM service_event_items WHERE event_id = ?", (event_id,)
    )
    items_ids = [i["item_id"] for i in items]
    return ServiceEvent(**row, items_ids=items_ids)  # type: ignore[arg-type]


@router.get("/events", response_model=List[ServiceEvent])
def list_services(bike_id: Optional[int] = None) -> List[ServiceEvent]:
    query = "SELECT * FROM service_events"
    params: List[Any] = []
    if bike_id is not None:
        query += " WHERE bike_id = ?"
        params.append(bike_id)
    query += " ORDER BY date DESC"
    rows = db.fetch_all(query, tuple(params))
    results = []
    for row in rows:
        items = db.fetch_all(
            "SELECT item_id FROM service_event_items WHERE event_id = ?", (row["id"],)
        )
        items_ids = [i["item_id"] for i in items]
        results.append(ServiceEvent(**row, items_ids=items_ids))  # type: ignore[arg-type]
    return results


@router.put("/events/{event_id}", response_model=ServiceEvent)
def update_service(event_id: int, updates: ServiceEventUpdate) -> ServiceEvent:
    row = db.fetch_one("SELECT * FROM service_events WHERE id = ?", (event_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Service not found")
    update_data = updates.dict(exclude_unset=True)
    # update event fields
    if update_data:
        sets = []
        params: List[Any] = []
        for key in ["date", "km", "cost", "workshop", "note"]:
            if key in update_data:
                sets.append(f"{key} = ?")
                value = update_data[key]
                if isinstance(value, datetime):
                    value = value.isoformat()
                params.append(value)
        if sets:
            params.append(event_id)
            db.execute(f"UPDATE service_events SET {', '.join(sets)} WHERE id = ?", tuple(params))
    # update items
    if updates.items_ids is not None:
        # delete old links
        db.execute("DELETE FROM service_event_items WHERE event_id = ?", (event_id,))
        # insert new links
        for item_id in updates.items_ids:
            db.execute(
                "INSERT INTO service_event_items (event_id, item_id) VALUES (?, ?)",
                (event_id, item_id),
            )
    row = db.fetch_one("SELECT * FROM service_events WHERE id = ?", (event_id,))
    items = db.fetch_all(
        "SELECT item_id FROM service_event_items WHERE event_id = ?", (event_id,)
    )
    items_ids = [i["item_id"] for i in items]
    return ServiceEvent(**row, items_ids=items_ids)  # type: ignore[arg-type]


@router.delete("/events/{event_id}")
def delete_service(event_id: int) -> Dict[str, str]:
    row = db.fetch_one("SELECT * FROM service_events WHERE id = ?", (event_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Service not found")
    db.execute("DELETE FROM service_events WHERE id = ?", (event_id,))
    return {"detail": "Service deleted"}


########## Odometer Endpoints ##########


@router.post("/readings", response_model=OdometerReading)
def create_reading(reading: OdometerReadingCreate) -> OdometerReading:
    bike = db.fetch_one("SELECT * FROM bikes WHERE id = ?", (reading.bike_id,))
    if not bike:
        raise HTTPException(status_code=404, detail="Bike not found")
    reading_id = db.execute(
        "INSERT INTO odometer_readings (bike_id, date, km) VALUES (?, ?, ?)",
        (reading.bike_id, reading.date.isoformat(), reading.km),
    )
    # also update bike's odometer if greater
    if reading.km > (bike["odometer"] or 0):
        db.execute("UPDATE bikes SET odometer = ? WHERE id = ?", (reading.km, reading.bike_id))
    row = db.fetch_one("SELECT * FROM odometer_readings WHERE id = ?", (reading_id,))
    return OdometerReading(**row)  # type: ignore[arg-type]


@router.get("/readings/{reading_id}", response_model=OdometerReading)
def get_reading(reading_id: int) -> OdometerReading:
    row = db.fetch_one("SELECT * FROM odometer_readings WHERE id = ?", (reading_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Reading not found")
    return OdometerReading(**row)  # type: ignore[arg-type]


@router.get("/readings", response_model=List[OdometerReading])
def list_readings(bike_id: Optional[int] = None) -> List[OdometerReading]:
    query = "SELECT * FROM odometer_readings"
    params: List[Any] = []
    if bike_id is not None:
        query += " WHERE bike_id = ?"
        params.append(bike_id)
    query += " ORDER BY date DESC"
    rows = db.fetch_all(query, tuple(params))
    return [OdometerReading(**r) for r in rows]  # type: ignore[list-item]


@router.delete("/readings/{reading_id}")
def delete_reading(reading_id: int) -> Dict[str, str]:
    row = db.fetch_one("SELECT * FROM odometer_readings WHERE id = ?", (reading_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Reading not found")
    db.execute("DELETE FROM odometer_readings WHERE id = ?", (reading_id,))
    return {"detail": "Reading deleted"}


########## Alert Endpoint ##########


@router.get("/alerts", response_model=List[Alert])
def get_alerts(bike_id: int, umbral_km: int = 100, umbral_days: int = 30) -> List[Alert]:
    """Calculate and return alert statuses for all active items on the given bike.

    The "lo que ocurra primero" rule is applied: whichever limit (km or
    months) is reached first triggers a "Vencido" status. If an item is
    within the threshold (`umbral_km` or `umbral_days`) it is marked as
    "Próximo". Otherwise it is "OK".
    """
    # fetch current bike odometer and compute average km per day (last 30 days)
    bike = db.fetch_one("SELECT * FROM bikes WHERE id = ?", (bike_id,))
    if not bike:
        raise HTTPException(status_code=404, detail="Bike not found")
    current_km = bike["odometer"] or 0
    # compute km per day over last 30 days from readings
    readings = db.fetch_all(
        "SELECT * FROM odometer_readings WHERE bike_id = ? ORDER BY date DESC",
        (bike_id,),
    )
    km_per_day = None
    if len(readings) >= 2:
        latest = readings[0]
        for r in readings[1:]:
            dt_latest = datetime.fromisoformat(latest["date"])
            dt_prev = datetime.fromisoformat(r["date"])
            days = (dt_latest - dt_prev).days
            if days > 0:
                km_per_day = (latest["km"] - r["km"]) / days
                break
    if km_per_day is None:
        km_per_day = 0.0

    items = db.fetch_all(
        "SELECT * FROM maintenance_items WHERE bike_id = ? AND active = 1",
        (bike_id,),
    )
    alerts: List[Alert] = []
    now = datetime.utcnow()
    # build map from item_id to last service event
    # query last event per item
    for item in items:
        item_id = item["id"]
        # last service event for this item
        res = db.fetch_one(
            "SELECT se.date, se.km FROM service_events se "
            "JOIN service_event_items sei ON sei.event_id = se.id "
            "WHERE sei.item_id = ? ORDER BY se.date DESC LIMIT 1",
            (item_id,),
        )
        if res:
            last_date = datetime.fromisoformat(res["date"])
            last_km = res["km"]
        else:
            # if no service events, use first odometer reading or bike created_at
            # find earliest reading
            earliest = db.fetch_one(
                "SELECT date, km FROM odometer_readings WHERE bike_id = ? ORDER BY date ASC LIMIT 1",
                (bike_id,),
            )
            if earliest:
                last_date = datetime.fromisoformat(earliest["date"])
                last_km = earliest["km"]
            else:
                # fallback to now and 0
                last_date = now
                last_km = 0
        interval_km = item["interval_km"]
        interval_months = item["interval_months"]
        # compute next due
        next_km = last_km + interval_km if interval_km else None
        next_date = (
            add_months(last_date, interval_months) if interval_months else None
        )
        # compute remaining
        km_remaining = (next_km - current_km) if next_km is not None else None
        days_remaining = None
        if next_date is not None:
            days_remaining = (next_date - now).days
        # determine status
        status = "OK"
        due_by_km = (
            km_remaining is not None and km_remaining <= 0
        )  # overdue by km
        due_by_time = (
            days_remaining is not None and days_remaining <= 0
        )  # overdue by time
        if due_by_km or due_by_time:
            status = "Vencido"
        else:
            # imminent if within threshold
            imminent_km = (
                km_remaining is not None and km_remaining <= umbral_km
            )
            imminent_time = (
                days_remaining is not None and days_remaining <= umbral_days
            )
            if imminent_km or imminent_time:
                status = "Próximo"
        alerts.append(
            Alert(
                item_id=item_id,
                item_name=item["name"],
                status=status,
                next_km=next_km,
                next_date=next_date,
                km_remaining=km_remaining,
                days_remaining=days_remaining,
                last_service_km=last_km,
                last_service_date=last_date,
                interval_km=interval_km,
                interval_months=interval_months,
            )
        )
    return alerts
