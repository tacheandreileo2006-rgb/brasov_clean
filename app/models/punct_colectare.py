from datetime import date
from typing import Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PunctColectare(Base):
    __tablename__ = "puncte_colectare"

    id: Mapped[int] = mapped_column(primary_key=True)
    adresa: Mapped[str] = mapped_column(String(200))
    latitudine: Mapped[float] = mapped_column()
    longitudine: Mapped[float] = mapped_column()
    tip_colectare: Mapped[str] = mapped_column(String(50))
    numar_containere: Mapped[int] = mapped_column(default=1)
    capacitate_totala_l: Mapped[int] = mapped_column(default=1100)
    grad_umplere: Mapped[int] = mapped_column(default=0)
    ultima_colectare: Mapped[Optional[date]] = mapped_column(default=None)
    urmatoarea_colectare: Mapped[Optional[date]] = mapped_column(default=None)
    stare: Mapped[str] = mapped_column(String(30), default="Funcțional")
    observatii: Mapped[Optional[str]] = mapped_column(Text, default=None)

    # Cheia străină: cartierul în care se află punctul
    cartier_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cartiere.id"), default=None)
    cartier: Mapped[Optional["Cartier"]] = relationship()

    @property
    def nivel(self) -> str:
        # Încadrarea punctului după gradul de umplere
        if self.grad_umplere >= 90:
            return "urgent"
        if self.grad_umplere >= 70:
            return "aproape plin"
        return "normal"