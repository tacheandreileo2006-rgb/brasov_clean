from fastapi import APIRouter, Depends, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Cartier, Sesizare
from app.services.date_demo_sesizari import TIPURI_SESIZARI
from app.templating import templates

router = APIRouter(prefix="/sesizari")

PRIORITATI = ["Scăzută", "Medie", "Ridicată"]
STATUSURI = ["Nouă", "În lucru", "Rezolvată", "Respinsă"]


@router.get("")
def lista_sesizari(
    request: Request,
    q: str = "",
    tip: str = "",
    status: str = "",
    prioritate: str = "",
    cartier: str = "",
    db: Session = Depends(get_db),
):
    interogare = db.query(Sesizare).options(
        joinedload(Sesizare.cartier),
        joinedload(Sesizare.operatiune),
    )

    if q:
        text_cautat = f"%{q}%"
        interogare = interogare.filter(
            or_(
                Sesizare.adresa.ilike(text_cautat),
                Sesizare.descriere.ilike(text_cautat),
            )
        )

    if tip:
        interogare = interogare.filter(Sesizare.tip == tip)

    if status:
        interogare = interogare.filter(Sesizare.status == status)

    if prioritate:
        interogare = interogare.filter(Sesizare.prioritate == prioritate)

    if cartier.isdigit():
        interogare = interogare.filter(Sesizare.cartier_id == int(cartier))

    sesizari = interogare.order_by(Sesizare.data.desc(), Sesizare.id.desc()).all()

    return templates.TemplateResponse(
        request,
        "sesizari.html",
        {
            "sesizari": sesizari,
            "pagina": "sesizari",
            "q": q,
            "tip_ales": tip,
            "status_ales": status,
            "prioritate_aleasa": prioritate,
            "cartier_ales": cartier,
            "tipuri": TIPURI_SESIZARI,
            "statusuri": STATUSURI,
            "prioritati": PRIORITATI,
            "cartiere": db.query(Cartier).order_by(Cartier.nume).all(),
        },
    )