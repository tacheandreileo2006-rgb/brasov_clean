from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import Cartier, Operatiune, Sesizare
from app.services.date_demo import POZITII_DEMO

TIPURI_SESIZARI = [
    "Coș de gunoi plin",
    "Deșeuri abandonate",
    "Stradă murdară",
    "Necesitate de spălare",
    "Colectare întârziată",
]

# Descrieri generice pentru datele DEMO (fără date personale)
DESCRIERI = {
    "Coș de gunoi plin": "Coșul de gunoi de la adresă este plin și se revarsă.",
    "Deșeuri abandonate": "Deșeuri voluminoase au fost lăsate lângă trotuar.",
    "Stradă murdară": "Strada are nevoie de curățare.",
    "Necesitate de spălare": "Carosabilul sau trotuarul necesită spălare.",
    "Colectare întârziată": "Containerele nu au fost golite la data programată.",
}

PRIORITATI_DEMO = ["Scăzută", "Medie", "Ridicată"]
STATUSURI_DEMO = ["Nouă", "În lucru", "Rezolvată", "Nouă", "Respinsă"]


def populeaza_sesizari_demo(db: Session) -> None:
    # Dacă există deja sesizări, nu mai adăugăm nimic
    if db.query(Sesizare).count() > 0:
        return

    cartiere = db.query(Cartier).order_by(Cartier.id).all()
    if not cartiere:
        return

    azi = date.today()
    sesizari = []
    for i in range(10):
        tip = TIPURI_SESIZARI[i % 5]
        status = STATUSURI_DEMO[i % 5]
        idx_cartier = i % len(cartiere)
        cartier = cartiere[idx_cartier]

        # Sesizările în lucru sau rezolvate sunt legate de o operațiune din același cartier
        operatiune = None
        if status in ("În lucru", "Rezolvată"):
            operatiune = (
                db.query(Operatiune)
                .filter(Operatiune.cartier_id == cartier.id)
                .order_by(Operatiune.id)
                .first()
            )

        # Locația: lângă punctul de bază al cartierului (fictivă)
        baza_lat, baza_lng = POZITII_DEMO[idx_cartier % len(POZITII_DEMO)]

        sesizari.append(
            Sesizare(
                data=azi - timedelta(days=i % 6),
                tip=tip,
                adresa=f"Str. Demo S{i + 1}, {cartier.nume}",
                descriere="(DEMO) " + DESCRIERI[tip],
                prioritate=PRIORITATI_DEMO[i % 3],
                status=status,
                latitudine=baza_lat - 0.0006,
                longitudine=baza_lng + 0.0006,
                cartier=cartier,
                operatiune=operatiune,
            )
        )

    db.add_all(sesizari)
    db.commit()