from fastapi import APIRouter, Depends, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Angajat
from app.templating import templates

# Toate rutele din acest fișier încep cu /angajati
router = APIRouter(prefix="/angajati")

STATUSURI = ["Activ", "În concediu", "Inactiv"]


@router.get("")
def lista_angajati(
    request: Request,
    q: str = "",
    status: str = "",
    db: Session = Depends(get_db),
):
    interogare = db.query(Angajat).options(joinedload(Angajat.utilaj))

    if q:
        text_cautat = f"%{q}%"
        interogare = interogare.filter(
            or_(
                Angajat.nume.ilike(text_cautat),
                Angajat.prenume.ilike(text_cautat),
                Angajat.telefon.ilike(text_cautat),
            )
        )

    if status:
        interogare = interogare.filter(Angajat.status == status)

    angajati = interogare.order_by(Angajat.nume, Angajat.prenume).all()

    return templates.TemplateResponse(
        request,
        "angajati.html",
        {
            "angajati": angajati,
            "pagina": "angajati",
            "q": q,
            "status_ales": status,
            "statusuri": STATUSURI,
        },
    )