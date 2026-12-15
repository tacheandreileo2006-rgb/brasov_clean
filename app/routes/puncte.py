from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import and_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Cartier, PunctColectare
from app.services.date_demo_puncte import TIPURI_COLECTARE
from app.services.simulare import LAT_MAX, LAT_MIN, LNG_MAX, LNG_MIN
from app.templating import templates

router = APIRouter(prefix="/puncte")

STARI = ["Funcțional", "Deteriorat", "În reparație", "Dezafectat"]


# ---------- Funcții ajutătoare ----------

def date_pentru_formular(
    db: Session,
    valori: dict,
    titlu: str,
    actiune: str,
    eroare: Optional[str] = None,
) -> dict:
    return {
        "pagina": "puncte",
        "titlu": titlu,
        "actiune": actiune,
        "tipuri": TIPURI_COLECTARE,
        "stari": STARI,
        "cartiere": db.query(Cartier).order_by(Cartier.nume).all(),
        "valori": valori,
        "eroare": eroare,
    }


def valori_din_punct(p: PunctColectare) -> dict:
    # Transformă un punct din baza de date în texte pentru câmpurile formularului
    return {
        "adresa": p.adresa,
        "cartier_id": "" if p.cartier_id is None else str(p.cartier_id),
        "latitudine": str(p.latitudine),
        "longitudine": str(p.longitudine),
        "tip_colectare": p.tip_colectare,
        "numar_containere": str(p.numar_containere),
        "capacitate_totala_l": str(p.capacitate_totala_l),
        "grad_umplere": str(p.grad_umplere),
        "ultima_colectare": p.ultima_colectare.isoformat() if p.ultima_colectare else "",
        "urmatoarea_colectare": p.urmatoarea_colectare.isoformat() if p.urmatoarea_colectare else "",
        "stare": p.stare,
        "observatii": p.observatii or "",
    }


def valideaza(valori: dict):
    # Returnează (date_curate, None) dacă totul e bine, sau (None, mesaj_eroare)
    if not valori["latitudine"] or not valori["longitudine"]:
        return None, "Alege locația pe hartă (click) sau completează coordonatele."

    try:
        lat = float(valori["latitudine"])
        lng = float(valori["longitudine"])
        containere = int(valori["numar_containere"])
        capacitate = int(valori["capacitate_totala_l"])
        grad = int(valori["grad_umplere"])
        ultima = (
            date.fromisoformat(valori["ultima_colectare"]) if valori["ultima_colectare"] else None
        )
        urmatoarea = (
            date.fromisoformat(valori["urmatoarea_colectare"]) if valori["urmatoarea_colectare"] else None
        )
        id_cartier = int(valori["cartier_id"]) if valori["cartier_id"] else None
    except ValueError:
        return None, "Verifică numerele și datele introduse."

    if not (LAT_MIN <= lat <= LAT_MAX and LNG_MIN <= lng <= LNG_MAX):
        return None, "Coordonatele sunt în afara zonei hărții Brașovului."
    if containere < 1:
        return None, "Punctul trebuie să aibă cel puțin un container."
    if capacitate < 1:
        return None, "Capacitatea trebuie să fie un număr pozitiv."
    if not (0 <= grad <= 100):
        return None, "Gradul de umplere trebuie să fie între 0 și 100."
    if ultima and urmatoarea and urmatoarea < ultima:
        return None, "Următoarea colectare nu poate fi înaintea celei anterioare."

    date_curate = {
        "adresa": valori["adresa"].strip(),
        "cartier_id": id_cartier,
        "latitudine": lat,
        "longitudine": lng,
        "tip_colectare": valori["tip_colectare"],
        "numar_containere": containere,
        "capacitate_totala_l": capacitate,
        "grad_umplere": grad,
        "ultima_colectare": ultima,
        "urmatoarea_colectare": urmatoarea,
        "stare": valori["stare"],
        "observatii": valori["observatii"].strip() or None,
    }
    return date_curate, None


# ---------- Lista ----------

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


# ---------- Adăugare ----------

@router.get("/nou")
def formular_punct_nou(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request,
        "punct_form.html",
        date_pentru_formular(db, {}, "Adaugă punct de colectare", "/puncte/nou"),
    )


@router.post("/nou")
def salveaza_punct(
    request: Request,
    adresa: str = Form(...),
    tip_colectare: str = Form(...),
    stare: str = Form(...),
    cartier_id: str = Form(""),
    latitudine: str = Form(""),
    longitudine: str = Form(""),
    numar_containere: str = Form(""),
    capacitate_totala_l: str = Form(""),
    grad_umplere: str = Form(""),
    ultima_colectare: str = Form(""),
    urmatoarea_colectare: str = Form(""),
    observatii: str = Form(""),
    db: Session = Depends(get_db),
):
    valori = {
        "adresa": adresa,
        "tip_colectare": tip_colectare,
        "stare": stare,
        "cartier_id": cartier_id,
        "latitudine": latitudine,
        "longitudine": longitudine,
        "numar_containere": numar_containere,
        "capacitate_totala_l": capacitate_totala_l,
        "grad_umplere": grad_umplere,
        "ultima_colectare": ultima_colectare,
        "urmatoarea_colectare": urmatoarea_colectare,
        "observatii": observatii,
    }

    date_curate, eroare = valideaza(valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "punct_form.html",
            date_pentru_formular(db, valori, "Adaugă punct de colectare", "/puncte/nou", eroare),
            status_code=400,
        )

    db.add(PunctColectare(**date_curate))
    db.commit()
    return RedirectResponse("/puncte", status_code=303)


# ---------- Editare ----------

@router.get("/{punct_id}/editare")
def formular_editare(punct_id: int, request: Request, db: Session = Depends(get_db)):
    punct = db.get(PunctColectare, punct_id)
    if punct is None:
        raise HTTPException(status_code=404, detail="Punctul nu există")

    return templates.TemplateResponse(
        request,
        "punct_form.html",
        date_pentru_formular(
            db,
            valori_din_punct(punct),
            f"Editează punctul de colectare #{punct.id}",
            f"/puncte/{punct.id}/editare",
        ),
    )


@router.post("/{punct_id}/editare")
def salveaza_editare(
    punct_id: int,
    request: Request,
    adresa: str = Form(...),
    tip_colectare: str = Form(...),
    stare: str = Form(...),
    cartier_id: str = Form(""),
    latitudine: str = Form(""),
    longitudine: str = Form(""),
    numar_containere: str = Form(""),
    capacitate_totala_l: str = Form(""),
    grad_umplere: str = Form(""),
    ultima_colectare: str = Form(""),
    urmatoarea_colectare: str = Form(""),
    observatii: str = Form(""),
    db: Session = Depends(get_db),
):
    punct = db.get(PunctColectare, punct_id)
    if punct is None:
        raise HTTPException(status_code=404, detail="Punctul nu există")

    valori = {
        "adresa": adresa,
        "tip_colectare": tip_colectare,
        "stare": stare,
        "cartier_id": cartier_id,
        "latitudine": latitudine,
        "longitudine": longitudine,
        "numar_containere": numar_containere,
        "capacitate_totala_l": capacitate_totala_l,
        "grad_umplere": grad_umplere,
        "ultima_colectare": ultima_colectare,
        "urmatoarea_colectare": urmatoarea_colectare,
        "observatii": observatii,
    }

    date_curate, eroare = valideaza(valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "punct_form.html",
            date_pentru_formular(
                db, valori, f"Editează punctul de colectare #{punct_id}",
                f"/puncte/{punct_id}/editare", eroare,
            ),
            status_code=400,
        )

    for camp, valoare in date_curate.items():
        setattr(punct, camp, valoare)
    db.commit()
    return RedirectResponse("/puncte", status_code=303)


# ---------- Ștergere ----------

@router.post("/{punct_id}/sterge")
def sterge_punct(punct_id: int, db: Session = Depends(get_db)):
    punct = db.get(PunctColectare, punct_id)
    if punct is None:
        raise HTTPException(status_code=404, detail="Punctul nu există")

    db.delete(punct)
    db.commit()
    return RedirectResponse("/puncte", status_code=303)