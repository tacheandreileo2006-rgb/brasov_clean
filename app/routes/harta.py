from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session, joinedload, selectinload

from app.database import get_db
from app.models import Utilaj
from app.services.simulare import pas_simulare
from app.templating import templates

router = APIRouter(prefix="/harta")


def utilaje_ca_lista(db: Session) -> list:
    # Doar utilajele care au o poziție cunoscută
    utilaje = (
        db.query(Utilaj)
        .options(joinedload(Utilaj.cartier), selectinload(Utilaj.angajati))
        .filter(Utilaj.latitudine.isnot(None), Utilaj.longitudine.isnot(None))
        .order_by(Utilaj.id)
        .all()
    )

    rezultat = []
    for u in utilaje:
        rezultat.append(
            {
                "id": u.id,
                "denumire": u.denumire,
                "numar": u.numar_inmatriculare,
                "tip": u.tip,
                "status": u.status,
                "zona": u.cartier.nume if u.cartier else "—",
                "personal": ", ".join(f"{a.prenume} {a.nume}" for a in u.angajati) or "—",
                "lat": u.latitudine,
                "lng": u.longitudine,
                "actualizare": (
                    u.ultima_actualizare_pozitie.strftime("%d.%m.%Y %H:%M:%S")
                    if u.ultima_actualizare_pozitie
                    else "—"
                ),
            }
        )
    return rezultat


@router.get("")
def pagina_harta(request: Request):
    return templates.TemplateResponse(request, "harta.html", {"pagina": "harta"})


@router.get("/utilaje.json")
def utilaje_pe_harta(db: Session = Depends(get_db)):
    return utilaje_ca_lista(db)


@router.post("/simulare/pas")
def un_pas_de_simulare(db: Session = Depends(get_db)):
    # Mută utilajele un pas, apoi trimite noile poziții înapoi la hartă
    pas_simulare(db)
    return utilaje_ca_lista(db)