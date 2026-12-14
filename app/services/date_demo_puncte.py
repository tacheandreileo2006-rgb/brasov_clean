from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import Cartier, PunctColectare
from app.services.date_demo import POZITII_DEMO

TIPURI_COLECTARE = [
    "Deșeuri menajere",
    "Plastic și metal",
    "Hârtie și carton",
    "Sticlă",
    "Biodeșeuri",
]

# Mici deplasări (lat, lng) față de punctul de bază al cartierului,
# pentru cele 3 puncte DEMO dintr-un cartier
DEPLASARI = [(0.0010, -0.0015), (-0.0012, 0.0010), (0.0005, 0.0020)]


def populeaza_puncte_demo(db: Session) -> None:
    # Dacă există deja puncte, nu mai adăugăm nimic
    if db.query(PunctColectare).count() > 0:
        return

    cartiere = db.query(Cartier).order_by(Cartier.id).all()
    if not cartiere:
        return

    azi = date.today()
    puncte = []
    for i in range(30):
        idx_cartier = i % len(cartiere)
        cartier = cartiere[idx_cartier]
        baza_lat, baza_lng = POZITII_DEMO[idx_cartier % len(POZITII_DEMO)]
        d_lat, d_lng = DEPLASARI[(i // len(cartiere)) % len(DEPLASARI)]

        numar_containere = 1 + i % 4
        deteriorat = (i % 10 == 9)

        punct = PunctColectare(
            adresa=f"Str. Demo {i + 1}, {cartier.nume}",
            latitudine=baza_lat + d_lat,
            longitudine=baza_lng + d_lng,
            tip_colectare=TIPURI_COLECTARE[i % len(TIPURI_COLECTARE)],
            numar_containere=numar_containere,
            capacitate_totala_l=numar_containere * 1100,
            grad_umplere=(i * 37) % 101,
            ultima_colectare=azi - timedelta(days=1 + i % 6),
            urmatoarea_colectare=azi + timedelta(days=1 + i % 5),
            stare="Deteriorat" if deteriorat else "Funcțional",
            observatii="Container deteriorat (DEMO)" if deteriorat else None,
            cartier=cartier,
        )
        puncte.append(punct)

    db.add_all(puncte)
    db.commit()