from fastapi import APIRouter, Depends, Request
from sqlalchemy import and_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Cartier, PunctColectare
from app.templating import templates

router = APIRouter(prefix="/puncte")


@router.get("")
def lista_puncte(
    request: Request,
    q: str = "",
    cartier: str = "",
    nivel: str = "",
    db: Session = Depends(get_db),
):
    interogare = db.query(PunctColectare).options(joinedload(PunctColectare.cartier))

    if q:
        interogare = interogare.filter(PunctColectare.adresa.ilike(f"%{q}%"))

    if cartier.isdigit():
        interogare = interogare.filter(PunctColectare.cartier_id == int(cartier))

    if nivel == "urgent":
        interogare = interogare.filter(PunctColectare.grad_umplere >= 90)
    elif nivel == "aproape":
        interogare = interogare.filter(
            and_(PunctColectare.grad_umplere >= 70, PunctColectare.grad_umplere < 90)
        )
    elif nivel == "normal":
        interogare = interogare.filter(PunctColectare.grad_umplere < 70)

    puncte = interogare.order_by(PunctColectare.id).all()

    return templates.TemplateResponse(
        request,
        "puncte.html",
        {
            "puncte": puncte,
            "pagina": "puncte",
            "q": q,
            "cartier_ales": cartier,
            "nivel_ales": nivel,
            "cartiere": db.query(Cartier).order_by(Cartier.nume).all(),
        },
    )