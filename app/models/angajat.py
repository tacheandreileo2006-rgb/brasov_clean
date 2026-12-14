from datetime import date
from typing import Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Angajat(Base):
    __tablename__ = "angajati"

    id: Mapped[int] = mapped_column(primary_key=True)
    nume: Mapped[str] = mapped_column(String(50))
    prenume: Mapped[str] = mapped_column(String(50))
    functie: Mapped[str] = mapped_column(String(50))
    telefon: Mapped[Optional[str]] = mapped_column(String(20), default=None)
    email: Mapped[Optional[str]] = mapped_column(String(100), default=None)
    data_angajarii: Mapped[Optional[date]] = mapped_column(default=None)
    are_permis: Mapped[bool] = mapped_column(default=False)
    categorie_permis: Mapped[Optional[str]] = mapped_column(String(10), default=None)
    status: Mapped[str] = mapped_column(String(30), default="Activ")
    program_lucru: Mapped[Optional[str]] = mapped_column(String(50), default=None)

    # Cheia străină: id-ul utilajului atribuit angajatului
    utilaj_id: Mapped[Optional[int]] = mapped_column(ForeignKey("utilaje.id"), default=None)

    # Obiectul Utilaj corespunzător (accesibil ca angajat.utilaj)
    utilaj: Mapped[Optional["Utilaj"]] = relationship(back_populates="angajati")