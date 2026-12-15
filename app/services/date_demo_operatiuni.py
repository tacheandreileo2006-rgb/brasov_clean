from datetime import date, time, timedelta

from sqlalchemy.orm import Session

from app.models import Angajat, Cartier, Operatiune, Utilaj
from app.services.date_demo import POZITII_DEMO

TIPURI_OPERATIUNI = [
    "Colectare deșeuri",
    "Spălare străzi",
    "Măturare străzi",
    "Curățare puncte de colectare",
    "Transport deșeuri",
    "Intervenții speciale",
]

# Ce tip de utilaj se potrivește fiecărui tip de operațiune
TIP_UTILAJ = {
    "Colectare deșeuri": "Mașină de colectare",
    "Spălare străzi": "Mașină de spălat străzi",
    "Măturare străzi": "Mașină de măturat",
    "Curățare puncte de colectare": "Alt utilaj",
    "Transport deșeuri": "Autospecială de transport",
    "Intervenții speciale": "Alt utilaj",
}

# Mici deplasări (lat, lng) față de punctul de bază al cartierului,
# pentru cele două operațiuni DEMO dintr-un cartier
DEPLASARI = [(0.0008, 0.0012), (-0.0010, -0.0008)]


def populeaza_operatiuni_demo(db: Session) -> None:
    # Dacă există deja operațiuni, nu mai adăugăm nimic
    if db.query(Operatiune).count() > 0:
        return

    cartiere = db.query(Cartier).order_by(Cartier.id).all()
    utilaje = db.query(Utilaj).order_by(Utilaj.id).all()
    if not cartiere or not utilaje:
        return

    azi = date.today()
    operatiuni = []
    for i in range(20):
        tip = TIPURI_OPERATIUNI[i % 6]

        # Alegem un utilaj de tipul potrivit (sau oricare, dacă nu există)
        potrivite = [u for u in utilaje if u.tip == TIP_UTILAJ[tip]] or utilaje
        utilaj = potrivite[(i // 6) % len(potrivite)]
        angajat = db.query(Angajat).filter(Angajat.utilaj_id == utilaj.id).first()

        # Zile față de azi: de la -2 la +2
        diferenta_zile = (i % 5) - 2
        if diferenta_zile < 0:
            status = "Finalizată"
        elif diferenta_zile == 0:
            status = "În desfășurare" if i % 2 == 0 else "Finalizată"
        else:
            status = "Planificată"
        if i % 9 == 8:
            status = "Anulată"

        ora = 6 + (i % 4) * 2
        ora_sfarsit = time(ora + 3, 30) if status == "Finalizată" else None

        cantitate = None
        if tip in ("Colectare deșeuri", "Transport deșeuri") and status == "Finalizată":
            cantitate = 800 + i * 150

        # Locația: lângă punctul de bază al cartierului (fictivă)
        idx_cartier = i % len(cartiere)
        baza_lat, baza_lng = POZITII_DEMO[idx_cartier % len(POZITII_DEMO)]
        d_lat, d_lng = DEPLASARI[(i // len(cartiere)) % len(DEPLASARI)]

        operatiuni.append(
            Operatiune(
                tip=tip,
                data=azi + timedelta(days=diferenta_zile),
                ora_inceput=time(ora, 0),
                ora_sfarsit=ora_sfarsit,
                strada=f"Strada Demo {i + 1}",
                status=status,
                cantitate_deseuri_kg=cantitate,
                latitudine=baza_lat + d_lat,
                longitudine=baza_lng + d_lng,
                cartier=cartiere[idx_cartier],
                utilaj=utilaj,
                angajat=angajat,
            )
        )

    db.add_all(operatiuni)
    db.commit()