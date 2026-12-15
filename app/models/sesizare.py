from datetime import date
from typing import Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Sesizare(Base):
    __tablename__ = "sesizari"

    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[date] = mapped_column()
    tip: Mapped[str] = mapped_column(String(50))
    adresa: Mapped[str] = mapped_column(String(200))
    descriere: Mapped[str] = mapped_column(Text)
    prioritate: Mapped[str] = mapped_column(String(20), default="Medie")
    status: Mapped[str] = mapped_column(String(20), default="Nouă")

    # Locația sesizării pe hartă (opțională)
    latitudine: Mapped[Optional[float]] = mapped_column(default=None)
    longitudine: Mapped[Optional[float]] = mapped_column(default=None)

    # Două chei străine: cartierul și operațiunea trimisă să rezolve problema
    cartier_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cartiere.id"), default=None)
    operatiune_id: Mapped[Optional[int]] = mapped_column(ForeignKey("operatiuni.id"), default=None)

    cartier: Mapped[Optional["Cartier"]] = relationship()
    operatiune: Mapped[Optional["Operatiune"]] = relationship()