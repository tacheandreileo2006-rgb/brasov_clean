from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Cartier, Operatiune, Sesizare
from app.services.date_demo_sesizari import TIPURI_SESIZARI
from app.services.simulare import LAT_MAX, LAT_MIN, LNG_MAX, LNG_MIN
from app.templating import templates

router = APIRouter(prefix="/sesizari")

PRIORITATI = ["Scăzută", "Medie", "Ridicată"]
STATUSURI = ["Nouă", "În lucru", "Rezolvată", "Respinsă"]

# Statusurile pentru care o sesizare trebuie să aibă o operațiune asociată
STATUSURI_CU_OPERATIUNE = ("În lucru", "Rezolvată")


# ---------- Funcții ajutătoare ----------

def date_pentru_formular(
    db: Session,
    valori: dict,
    titlu: str,
    actiune: str,
    eroare: Optional[str] = None,
) -> dict:
    return {
        "pagina": "sesizari",
        "titlu": titlu,
        "actiune": actiune,
        "tipuri": TIPURI_SESIZARI,
        "prioritati": PRIORITATI,
        "statusuri": STATUSURI,
        "cartiere": db.query(Cartier).order_by(Cartier.nume).all(),
        "operatiuni": (
            db.query(Operatiune)
            .options(joinedload(Operatiune.cartier))
            .order_by(Operatiune.data.desc(), Operatiune.id.desc())
            .all()
        ),
        "valori": valori,
        "eroare": eroare,
    }


def valori_din_sesizare(s: Sesizare) -> dict:
    # Transformă o sesizare din baza de date în texte pentru câmpurile formularului
    return {
        "data": s.data.isoformat(),
        "tip": s.tip,
        "adresa": s.adresa,
        "cartier_id": "" if s.cartier_id is None else str(s.cartier_id),
        "descriere": s.descriere,
        "prioritate": s.prioritate,
        "status": s.status,
        "operatiune_id": "" if s.operatiune_id is None else str(s.operatiune_id),
        "latitudine": "" if s.latitudine is None else str(s.latitudine),
        "longitudine": "" if s.longitudine is None else str(s.longitudine),
    }


def valideaza(valori: dict):
    # Returnează (date_curate, None) dacă totul e bine, sau (None, mesaj_eroare)
    try:
        data_s = date.fromisoformat(valori["data"])
        id_cartier = int(valori["cartier_id"]) if valori["cartier_id"] else None
        id_operatiune = int(valori["operatiune_id"]) if valori["operatiune_id"] else None
        lat = float(valori["latitudine"]) if valori["latitudine"].strip() else None
        lng = float(valori["longitudine"]) if valori["longitudine"].strip() else None
    except ValueError:
        return None, "Verifică data, locația și datele introduse."

    if data_s > date.today():
        return None, "Data sesizării nu poate fi în viitor."
    if id_cartier is None:
        return None, "Alege cartierul."
    if not valori["descriere"].strip():
        return None, "Completează descrierea sesizării."

    # Locația: ori amândouă coordonatele, ori niciuna
    if (lat is None) != (lng is None):
        return None, "Completează și latitudinea, și longitudinea, sau lasă-le pe amândouă goale."
    if lat is not None and not (LAT_MIN <= lat <= LAT_MAX and LNG_MIN <= lng <= LNG_MAX):
        return None, "Locația este în afara zonei hărții Brașovului."

    if valori["status"] in STATUSURI_CU_OPERATIUNE and id_operatiune is None:
        return None, "O sesizare în lucru sau rezolvată trebuie să aibă o operațiune asociată."

    date_curate = {
        "data": data_s,
        "tip": valori["tip"],
        "adresa": valori["adresa"].strip(),
        "descriere": valori["descriere"].strip(),
        "prioritate": valori["prioritate"],
        "status": valori["status"],
        "latitudine": lat,
        "longitudine": lng,
        "cartier_id": id_cartier,
        "operatiune_id": id_operatiune,
    }
    return date_curate, None


# ---------- Lista ----------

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


# ---------- Adăugare ----------

@router.get("/nou")
def formular_sesizare_noua(request: Request, db: Session = Depends(get_db)):
    # Formularul pornește cu data de azi, prioritate „Medie" și status „Nouă"
    valori_initiale = {
        "data": date.today().isoformat(),
        "prioritate": "Medie",
        "status": "Nouă",
    }
    return templates.TemplateResponse(
        request,
        "sesizare_form.html",
        date_pentru_formular(db, valori_initiale, "Adaugă sesizare", "/sesizari/nou"),
    )


@router.post("/nou")
def salveaza_sesizare(
    request: Request,
    data: str = Form(...),
    tip: str = Form(...),
    adresa: str = Form(...),
    descriere: str = Form(...),
    prioritate: str = Form(...),
    status: str = Form(...),
    cartier_id: str = Form(""),
    operatiune_id: str = Form(""),
    latitudine: str = Form(""),
    longitudine: str = Form(""),
    db: Session = Depends(get_db),
):
    valori = {
        "data": data,
        "tip": tip,
        "adresa": adresa,
        "descriere": descriere,
        "prioritate": prioritate,
        "status": status,
        "cartier_id": cartier_id,
        "operatiune_id": operatiune_id,
        "latitudine": latitudine,
        "longitudine": longitudine,
    }

    date_curate, eroare = valideaza(valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "sesizare_form.html",
            date_pentru_formular(db, valori, "Adaugă sesizare", "/sesizari/nou", eroare),
            status_code=400,
        )

    db.add(Sesizare(**date_curate))
    db.commit()
    return RedirectResponse("/sesizari", status_code=303)


# ---------- Editare ----------

@router.get("/{sesizare_id}/editare")
def formular_editare(sesizare_id: int, request: Request, db: Session = Depends(get_db)):
    sesizare = db.get(Sesizare, sesizare_id)
    if sesizare is None:
        raise HTTPException(status_code=404, detail="Sesizarea nu există")

    return templates.TemplateResponse(
        request,
        "sesizare_form.html",
        date_pentru_formular(
            db,
            valori_din_sesizare(sesizare),
            f"Editează sesizarea #{sesizare.id}",
            f"/sesizari/{sesizare.id}/editare",
        ),
    )


@router.post("/{sesizare_id}/editare")
def salveaza_editare(
    sesizare_id: int,
    request: Request,
    data: str = Form(...),
    tip: str = Form(...),
    adresa: str = Form(...),
    descriere: str = Form(...),
    prioritate: str = Form(...),
    status: str = Form(...),
    cartier_id: str = Form(""),
    operatiune_id: str = Form(""),
    latitudine: str = Form(""),
    longitudine: str = Form(""),
    db: Session = Depends(get_db),
):
    sesizare = db.get(Sesizare, sesizare_id)
    if sesizare is None:
        raise HTTPException(status_code=404, detail="Sesizarea nu există")

    valori = {
        "data": data,
        "tip": tip,
        "adresa": adresa,
        "descriere": descriere,
        "prioritate": prioritate,
        "status": status,
        "cartier_id": cartier_id,
        "operatiune_id": operatiune_id,
        "latitudine": latitudine,
        "longitudine": longitudine,
    }

    date_curate, eroare = valideaza(valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "sesizare_form.html",
            date_pentru_formular(
                db, valori, f"Editează sesizarea #{sesizare_id}",
                f"/sesizari/{sesizare_id}/editare", eroare,
            ),
            status_code=400,
        )

    for camp, valoare in date_curate.items():
        setattr(sesizare, camp, valoare)
    db.commit()
    return RedirectResponse("/sesizari", status_code=303)


# ---------- Ștergere ----------

@router.post("/{sesizare_id}/sterge")
def sterge_sesizare(sesizare_id: int, db: Session = Depends(get_db)):
    sesizare = db.get(Sesizare, sesizare_id)
    if sesizare is None:
        raise HTTPException(status_code=404, detail="Sesizarea nu există")

    db.delete(sesizare)
    db.commit()
    return RedirectResponse("/sesizari", status_code=303)