"""
Additive MariaDB migration for optional customer accounts.

Default: dry run only.
Apply only after creating and checking a complete database backup:
python migration_kundenkonto.py --apply --backup-confirmed

This script never deletes or rewrites existing orders. Existing orders receive
kunde_id=NULL and remain guest orders.
"""
import argparse

from sqlalchemy import inspect, text

from database import engine
from models import Kunde


def migrate(apply_changes: bool) -> None:
    if engine.dialect.name not in ("mysql", "mariadb"):
        raise RuntimeError(
            f"Dieses Migrationsskript erwartet MariaDB/MySQL, gefunden: {engine.dialect.name}"
        )

    inspector = inspect(engine)
    if not inspector.has_table("bestellungen"):
        raise RuntimeError("Die Tabelle 'bestellungen' wurde nicht gefunden.")

    actions = []

    if not inspector.has_table("kunden"):
        actions.append("Neue Tabelle 'kunden' mit allen Modellfeldern anlegen.")
    else:
        existing_customer_columns = {
            column["name"] for column in inspector.get_columns("kunden")
        }
        required_customer_columns = {
            column.name for column in Kunde.__table__.columns
        }
        missing = sorted(required_customer_columns - existing_customer_columns)
        if missing:
            raise RuntimeError(
                "Die vorhandene Tabelle 'kunden' ist unvollständig. "
                "Fehlende Spalten: " + ", ".join(missing)
                + ". Es wurden keine Änderungen vorgenommen."
            )

    order_columns = {
        column["name"] for column in inspector.get_columns("bestellungen")
    }
    if "kunde_id" not in order_columns:
        actions.append("Nullable-Spalte bestellungen.kunde_id hinzufügen.")

    indexes = {
        index["name"] for index in inspector.get_indexes("bestellungen")
    }
    if "ix_bestellungen_kunde_id" not in indexes:
        actions.append("Index ix_bestellungen_kunde_id hinzufügen.")

    foreign_keys = inspector.get_foreign_keys("bestellungen")
    has_customer_fk = any(
        fk.get("constrained_columns") == ["kunde_id"]
        and fk.get("referred_table") == "kunden"
        for fk in foreign_keys
    )
    if not has_customer_fk:
        actions.append(
            "Foreign Key bestellungen.kunde_id -> kunden.id hinzufügen."
        )

    if not actions:
        print("Datenbankstruktur ist bereits vollständig. Keine Änderung nötig.")
        return

    print("Geplante additive Änderungen:")
    for action in actions:
        print(" - " + action)

    if not apply_changes:
        print("\nTrockenlauf: Es wurde nichts verändert.")
        print("Nach geprüftem Backup mit --apply --backup-confirmed ausführen.")
        return

    if not inspector.has_table("kunden"):
        Kunde.__table__.create(bind=engine, checkfirst=True)

    inspector = inspect(engine)
    order_columns = {
        column["name"] for column in inspector.get_columns("bestellungen")
    }

    if "kunde_id" not in order_columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE bestellungen "
                    "ADD COLUMN kunde_id INTEGER NULL"
                )
            )

    inspector = inspect(engine)
    indexes = {
        index["name"] for index in inspector.get_indexes("bestellungen")
    }
    if "ix_bestellungen_kunde_id" not in indexes:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE INDEX ix_bestellungen_kunde_id "
                    "ON bestellungen (kunde_id)"
                )
            )

    inspector = inspect(engine)
    foreign_keys = inspector.get_foreign_keys("bestellungen")
    has_customer_fk = any(
        fk.get("constrained_columns") == ["kunde_id"]
        and fk.get("referred_table") == "kunden"
        for fk in foreign_keys
    )
    if not has_customer_fk:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE bestellungen "
                    "ADD CONSTRAINT fk_bestellungen_kunde_id "
                    "FOREIGN KEY (kunde_id) REFERENCES kunden (id)"
                )
            )

    print(
        "Migration abgeschlossen. Bestehende Bestellungen bleiben "
        "unverändert und haben kunde_id=NULL."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Optionale Kundenkonten sicher und additiv vorbereiten."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Änderungen tatsächlich ausführen (sonst nur Trockenlauf).",
    )
    parser.add_argument(
        "--backup-confirmed",
        action="store_true",
        help="Bestätigt, dass ein vollständiges DB-Backup erstellt und geprüft wurde.",
    )
    args = parser.parse_args()

    if args.apply and not args.backup_confirmed:
        parser.error(
            "--apply erfordert zusätzlich --backup-confirmed. "
            "Ohne geprüftes Backup nicht ausführen."
        )

    migrate(apply_changes=args.apply)
