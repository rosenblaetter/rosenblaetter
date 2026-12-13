
from datetime import datetime

from sqlalchemy import (
    String,
    Text,
    Numeric,
    Boolean,
    Integer,
    DateTime,
    ForeignKey,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Produkt(Base):
    __tablename__ = "produkte"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    kategorie: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    beschreibung: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    preis: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    bild_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    aktiv: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    lagerbestand: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    erstellt_am: Mapped[DateTime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp()
    )


class Kunde(Base):
    __tablename__ = "kunden"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    vorname: Mapped[str] = mapped_column(String(100), nullable=False)
    nachname: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True, nullable=False)
    passwort_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    telefon: Mapped[str | None] = mapped_column(String(40), nullable=True)
    strasse: Mapped[str | None] = mapped_column(String(200), nullable=True)
    plz: Mapped[str | None] = mapped_column(String(12), nullable=True)
    stadt: Mapped[str | None] = mapped_column(String(120), nullable=True)
    aktiv: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    erstellt_am: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp()
    )

    email_aenderung_token_hash: Mapped[str | None] = mapped_column(
        String(64), unique=True, nullable=True
    )
    email_aenderung_neu: Mapped[str | None] = mapped_column(
        String(200), nullable=True
    )
    email_aenderung_gueltig_bis: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    bestellungen: Mapped[list["Bestellung"]] = relationship(
        back_populates="kunde"
    )


class PasswortResetToken(Base):
    __tablename__ = "passwort_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    kunde_id: Mapped[int] = mapped_column(
        ForeignKey("kunden.id"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    erstellt_am: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.current_timestamp(), nullable=False
    )
    gueltig_bis: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    verwendet_am: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Bestellung(Base):
    __tablename__ = "bestellungen"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    kunde_id: Mapped[int | None] = mapped_column(
        ForeignKey("kunden.id"), nullable=True, index=True
    )

    kunde: Mapped[Kunde | None] = relationship(
        back_populates="bestellungen"
    )

    bestellnummer: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )

    kundenname: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    telefon: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    strasse: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    plz: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )

    stadt: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    lieferhinweis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    gesamtbetrag: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    zahlungsmethode: Mapped[str] = mapped_column(
        String(30),
        default="paypal",
        nullable=False
    )

    zahlungsstatus: Mapped[str] = mapped_column(
        String(30),
        default="offen",
        nullable=False
    )

    paypal_order_id: Mapped[str | None] = mapped_column(
        String(100),
        unique=True,
        nullable=True
    )

    paypal_capture_id: Mapped[str | None] = mapped_column(
        String(100),
        unique=True,
        nullable=True
    )

    bestellstatus: Mapped[str] = mapped_column(
        String(30),
        default="neu",
        nullable=False
    )

    # ========================================
    # KAUFBESTÄTIGUNG PER E-MAIL
    # ========================================

    email_status: Mapped[str] = mapped_column(
        String(30),
        default="nicht_versendet",
        nullable=False
    )

    email_gesendet_am: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    email_fehler: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )


    
    # BESTELLBENACHRICHTIGUNG AN DEN INHABER
    # ========================================

    inhaber_email_status: Mapped[str] = mapped_column(
        String(30),
        default="nicht_versendet",
        nullable=False
    )

    inhaber_email_gesendet_am: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    inhaber_email_fehler: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    erstellt_am: Mapped[DateTime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp()
    )

    positionen: Mapped[list["Bestellposition"]] = relationship(
        back_populates="bestellung",
        cascade="all, delete-orphan"
    )


class Bestellposition(Base):
    __tablename__ = "bestellpositionen"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    bestellung_id: Mapped[int] = mapped_column(
        ForeignKey("bestellungen.id"),
        nullable=False
    )

    produkt_id: Mapped[int | None] = mapped_column(
        ForeignKey("produkte.id"),
        nullable=True
    )

    produktname: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    einzelpreis: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    menge: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    bestellung: Mapped["Bestellung"] = relationship(
        back_populates="positionen"
    )

