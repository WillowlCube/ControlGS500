"""Seed script for the GS500 app.

This script populates a clean database with a default bike and the
predefined maintenance items for a Suzuki GS500. It can be run using
`python -m app.seed` from the backend folder. The script will not
overwrite existing bikes or items to avoid accidental data loss.
"""

from __future__ import annotations

import sys
from datetime import datetime

from . import db


def seed() -> None:
    db.init_db()
    # Check if bike already exists
    bike = db.fetch_one("SELECT * FROM bikes WHERE name = ?", ("Suzuki GS500",))
    if bike:
        print("Bike already exists. Seeding aborted.")
        return
    now = datetime.utcnow().isoformat()
    bike_id = db.execute(
        "INSERT INTO bikes (name, alias, year, odometer, photo_url, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        ("Suzuki GS500", None, 2005, 54000, None, now),
    )
    # Predefined maintenance items with (name, type, interval_km, interval_months, system)
    items = [
        ("Aceite y filtro", "R", 6000, 12, "Motor"),
        ("Filtro de aire - limpiar", "I", 3000, None, "Motor"),
        ("Filtro de aire - reemplazar", "R", 12000, None, "Motor"),
        ("Cadena de transmisión", "I", 1000, None, "Transmisión"),
        ("Líquido de frenos", "R", None, 24, "Frenos"),
        ("Mangueras de freno", "R", None, 48, "Frenos"),
        ("Bujías", "R", 12000, 24, "Motor"),
        ("Válvulas (taqués)", "I", 12000, 24, "Motor"),
        ("Embrague", "I", 12000, 24, "Transmisión"),
        ("Frenos", "I", 6000, 12, "Frenos"),
        ("Neumáticos", "I", 6000, 12, "Ruedas"),
        ("Dirección", "I", 12000, 24, "Chasis"),
        ("Horquilla delantera", "I", 12000, 24, "Suspensión"),
        ("Suspensión trasera", "I", 12000, 24, "Suspensión"),
        ("Pernos/tuercas del chasis", "T", 6000, 12, "Chasis"),
        ("Tuercas de culata y escape", "T", 6000, 12, "Motor"),
        ("Batería", "I", None, 12, "Eléctrico"),
    ]
    for name, typ, interval_km, interval_months, system in items:
        db.execute(
            "INSERT INTO maintenance_items (bike_id, name, type, interval_km, interval_months, system, active)"
            " VALUES (?, ?, ?, ?, ?, ?, 1)",
            (bike_id, name, typ, interval_km, interval_months, system),
        )
    print(f"Seed completed. Bike id: {bike_id}")


if __name__ == "__main__":
    seed()