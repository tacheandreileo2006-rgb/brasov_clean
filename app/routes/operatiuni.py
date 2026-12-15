from datetime import date

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Cartier, Operatiune
from app.services.date_demo_operatiuni import TIPURI_OPERATIUNI
from app.templating import templates

router = APIRouter(prefix="/operatiuni")

STATUSURI = ["Planificată", "În desfășurare", "Finalizată", "Anulată"]


@router.get("")
def lista_operatiuni(
    request: Request,
    q: str = "",
    tip: str = "",
    status: str = "",
    cartier: str = "",
    data: str = "",
    db: Session = Depends(get_db),
):
    interogare = db.query(Operatiune).options(
        joinedload(Operatiune.cartier),
        joinedload(Operatiune.utilaj),
        joinedload(Operatiune.angajat),
    )

    if q:
        interogare = interogare.filter(Operatiune.strada.ilike(f"%{q}%"))

    if tip:
        interogare = interogare.filter(Operatiune.tip == tip)

    if status:
        interogare = interogare.filter(Operatiune.status == status)

    if cartier.isdigit():
        interogare = interogare.filter(Operatiune.cartier_id == int(cartier))

    if data:
        try:
            interogare = interogare.filter(Operatiune.data == date.fromisoformat(data))
        except ValueError:
            pass  # o dată invalidă este ignorată

    operatiuni = interogare.order_by(Operatiune.data.desc(), Operatiune.ora_inceput).all()

    return templates.TemplateResponse(
        request,
        "operatiuni.html",
        {
            "operatiuni": operatiuni,
            "pagina": "operatiuni",
            "q": q,
            "tip_ales": tip,
            "status_ales": status,
            "cartier_ales": cartier,
            "data_aleasa": data,
            "tipuri": TIPURI_OPERATIUNI,
            "statusuri": STATUSURI,
            "cartiere": db.query(Cartier).order_by(Cartier.nume).all(),
        },
    )