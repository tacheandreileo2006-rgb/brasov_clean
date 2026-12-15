from datetime import datetime

from sqlalchemy.orm import Session

from app.models import PunctColectare, Utilaj
from app.services.date_demo import POZITII_DEMO

# Zonă de siguranță (aproximativă) în jurul Brașovului: nicio poziție nu iese din ea
LAT_MIN, LAT_MAX = 45.58, 45.71
LNG_MIN, LNG_MAX = 25.50, 25.68

# Circuitul DEMO: puncte (diferență de latitudine, diferență de longitudine)
# față de punctul de start al utilajului. Primul punct este chiar startul.
CIRCUIT = [
    (0.0, 0.0),
    (0.0025, 0.0020),
    (0.0040, 0.0060),
    (0.0015, 0.0090),
    (-0.0015, 0.0060),
    (-0.0020, 0.0020),
]

# Cât se deplasează un utilaj la fiecare pas (în grade; viteză mărită pentru demo)
PAS = 0.0005

# Pentru fiecare utilaj (după id): spre ce punct din circuit se îndreaptă acum
_tinta = {}

# Câți pași de simulare au trecut de la pornirea serverului
_numar_pasi = 0


def muta_utilaj(u: Utilaj) -> None:
    # Punctul de start al acestui utilaj, ales după id din lista de poziții DEMO
    baza_lat, baza_lng = POZITII_DEMO[(u.id - 1) % len(POZITII_DEMO)]

    # Punctul spre care merge acum
    indice = _tinta.get(u.id, 1)
    d_lat, d_lng = CIRCUIT[indice % len(CIRCUIT)]
    tinta_lat = baza_lat + d_lat
    tinta_lng = baza_lng + d_lng

    # Cât mai are de mers până acolo
    dif_lat = tinta_lat - u.latitudine
    dif_lng = tinta_lng - u.longitudine
    distanta = (dif_lat ** 2 + dif_lng ** 2) ** 0.5

    if distanta <= PAS:
        # A ajuns: se așază pe punct și își alege următorul punct din circuit
        u.latitudine = tinta_lat
        u.longitudine = tinta_lng
        _tinta[u.id] = (indice + 1) % len(CIRCUIT)
    else:
        # Face un pas în direcția țintei
        u.latitudine = u.latitudine + dif_lat / distanta * PAS
        u.longitudine = u.longitudine + dif_lng / distanta * PAS

    # Măsură de siguranță: poziția rămâne în zona Brașovului
    u.latitudine = min(max(u.latitudine, LAT_MIN), LAT_MAX)
    u.longitudine = min(max(u.longitudine, LNG_MIN), LNG_MAX)
    u.ultima_actualizare_pozitie = datetime.now()


def umple_puncte(db: Session) -> None:
    # Gradul de umplere crește treptat la punctele funcționale (simulare)
    global _numar_pasi
    _numar_pasi += 1

    puncte = db.query(PunctColectare).filter(PunctColectare.stare == "Funcțional").all()
    for p in puncte:
        # Fiecare punct crește la fiecare al treilea pas, în momente diferite
        if (p.id + _numar_pasi) % 3 == 0:
            p.grad_umplere = min(p.grad_umplere + 2, 100)


def pas_simulare(db: Session) -> None:
    # Se mișcă doar utilajele în activitate care au o poziție cunoscută
    utilaje = (
        db.query(Utilaj)
        .filter(
            Utilaj.status == "În activitate",
            Utilaj.latitudine.isnot(None),
            Utilaj.longitudine.isnot(None),
        )
        .all()
    )
    for u in utilaje:
        muta_utilaj(u)

    umple_puncte(db)
    db.commit()


def reseteaza_umplere(db: Session) -> None:
    # Readuce gradele de umplere la valorile DEMO inițiale
    for p in db.query(PunctColectare).all():
        p.grad_umplere = ((p.id - 1) * 37) % 101
    db.commit()