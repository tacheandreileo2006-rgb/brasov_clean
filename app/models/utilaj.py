from datetime import date, datetime
from typing import Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Utilaj(Base):
    __tablename__ = "utilaje"

    id: Mapped[int] = mapped_column(primary_key=True)
    denumire: Mapped[str] = mapped_column(String(100))
    tip: Mapped[str] = mapped_column(String(50))
    marca: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(50))
    an_fabricatie: Mapped[Optional[int]] = mapped_column(default=None)
    numar_inmatriculare: Mapped[str] = mapped_column(String(20), unique=True)
    combustibil: Mapped[str] = mapped_column(String(20))
    kilometraj: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String(30), default="Disponibil")
    data_ultima_revizie: Mapped[Optional[date]] = mapped_column(default=None)
    data_urmatoarea_revizie: Mapped[Optional[date]] = mapped_column(default=None)
    latitudine: Mapped[Optional[float]] = mapped_column(default=None)
    longitudine: Mapped[Optional[float]] = mapped_column(default=None)
    ultima_actualizare_pozitie: Mapped[Optional[datetime]] = mapped_column(default=None)

    # Cheia străină: id-ul cartierului în care lucrează utilajul
    cartier_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cartiere.id"), default=None)

    # Obiectul Cartier corespunzător (accesibil ca utilaj.cartier)
    cartier: Mapped[Optional["Cartier"]] = relationship(back_populates="utilaje")
    angajati: Mapped[list["Angajat"]] = relationship(back_populates="utilaj")