from typing import Optional

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Cartier(Base):
    __tablename__ = "cartiere"

    id: Mapped[int] = mapped_column(primary_key=True)
    nume: Mapped[str] = mapped_column(String(100), unique=True)
    suprafata_km2: Mapped[Optional[float]] = mapped_column(default=None)

    # Lista utilajelor alocate acestui cartier
    utilaje: Mapped[list["Utilaj"]] = relationship(back_populates="cartier")