from datetime import date, time
from typing import Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Operatiune(Base):
    __tablename__ = "operatiuni"

    id: Mapped[int] = mapped_column(primary_key=True)
    tip: Mapped[str] = mapped_column(String(50))
    data: Mapped[date] = mapped_column()
    ora_inceput: Mapped[time] = mapped_column()
    ora_sfarsit: Mapped[Optional[time]] = mapped_column(default=None)
    strada: Mapped[str] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(String(30), default="Planificată")
    cantitate_deseuri_kg: Mapped[Optional[int]] = mapped_column(default=None)
    observatii: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Locația operațiunii pe hartă (opțională)
    latitudine: Mapped[Optional[float]] = mapped_column(default=None)
    longitudine: Mapped[Optional[float]] = mapped_column(default=None)

    # Trei chei străine: cartierul, utilajul și angajatul responsabil
    cartier_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cartiere.id"), default=None)
    utilaj_id: Mapped[Optional[int]] = mapped_column(ForeignKey("utilaje.id"), default=None)
    angajat_id: Mapped[Optional[int]] = mapped_column(ForeignKey("angajati.id"), default=None)

    cartier: Mapped[Optional["Cartier"]] = relationship()
    utilaj: Mapped[Optional["Utilaj"]] = relationship()
    angajat: Mapped[Optional["Angajat"]] = relationship()