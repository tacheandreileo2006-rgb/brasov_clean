from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Folderul principal al proiectului (brasov_clean)
BASE_DIR = Path(__file__).resolve().parent.parent

# Adresa bazei de date: un fișier numit brasov_clean.db, în folderul principal
DATABASE_URL = f"sqlite:///{BASE_DIR / 'brasov_clean.db'}"

# "Motorul": legătura efectivă cu fișierul bazei de date
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# Fabrică de "sesiuni": o sesiune este o conversație cu baza de date
SessionLocal = sessionmaker(bind=engine, autoflush=False)


# Clasa de bază din care vor moșteni toate modelele (tabelele) noastre
class Base(DeclarativeBase):
    pass


# Funcție folosită de rute pentru a primi o sesiune și a o închide la final
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()