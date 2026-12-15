from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Cartier, Operatiune, Utilaj
from app.templating import templates

# Toate rutele din acest fișier încep cu /utilaje
router = APIRouter(prefix="/utilaje")

STATUSURI = [
    "Disponibil",
    "În activitate",
    "În mentenanță",
    "Defect",
    "Retras din activitate",
]

TIPURI = [
    "Mașină de colectare",
    "Mașină de spălat străzi",
    "Mașină de măturat",
    "Autospecială de transport",
    "Alt utilaj",
]

COMBUSTIBILI = ["Motorină", "Benzină", "Electric", "Hibrid"]


# ---------- Funcții ajutătoare ----------

def date_pentru_formular(
    db: Session,
    valori: dict,
    titlu: str,
    actiune: str,
    eroare: Optional[str] = None,
) -> dict:
    # Adună tot ce are nevoie pagina formularului
    return {
        "pagina": "utilaje",
        "titlu": titlu,
        "actiune": actiune,
        "tipuri": TIPURI,
        "combustibili": COMBUSTIBILI,
        "statusuri": STATUSURI,
        "cartiere": db.query(Cartier).order_by(Cartier.nume).all(),
        "valori": valori,
        "eroare": eroare,
    }


def valori_din_utilaj(u: Utilaj) -> dict:
    # Transformă un utilaj din baza de date în texte pentru câmpurile formularului
    return {
        "denumire": u.denumire,
        "tip": u.tip,
        "marca": u.marca,
        "model": u.model,
        "numar_inmatriculare": u.numar_inmatriculare,
        "combustibil": u.combustibil,
        "status": u.status,
        "an_fabricatie": "" if u.an_fabricatie is None else str(u.an_fabricatie),
        "kilometraj": str(u.kilometraj),
        "data_ultima_revizie": u.data_ultima_revizie.isoformat() if u.data_ultima_revizie else "",
        "data_urmatoarea_revizie": u.data_urmatoarea_revizie.isoformat() if u.data_urmatoarea_revizie else "",
        "cartier_id": "" if u.cartier_id is None else str(u.cartier_id),
    }


def valideaza(db: Session, valori: dict, id_curent: Optional[int] = None):
    # Returnează (date_curate, None) dacă totul e bine, sau (None, mesaj_eroare)
    try:
        date_curate = {
            "denumire": valori["denumire"].strip(),
            "tip": valori["tip"],
            "marca": valori["marca"].strip(),
            "model": valori["model"].strip(),
            "numar_inmatriculare": valori["numar_inmatriculare"].strip(),
            "combustibil": valori["combustibil"],
            "status": valori["status"],
            "an_fabricatie": int(valori["an_fabricatie"]) if valori["an_fabricatie"] else None,
            "kilometraj": int(valori["kilometraj"]) if valori["kilometraj"] else 0,
            "data_ultima_revizie": (
                date.fromisoformat(valori["data_ultima_revizie"])
                if valori["data_ultima_revizie"] else None
            ),
            "data_urmatoarea_revizie": (
                date.fromisoformat(valori["data_urmatoarea_revizie"])
                if valori["data_urmatoarea_revizie"] else None
            ),
            "cartier_id": int(valori["cartier_id"]) if valori["cartier_id"] else None,
        }
    except ValueError:
        return None, "Verifică numerele și datele introduse."

    nr = date_curate["numar_inmatriculare"]
    cautare = db.query(Utilaj).filter(Utilaj.numar_inmatriculare == nr)
    if id_curent is not None:
        # La editare, ignorăm utilajul pe care îl modificăm chiar acum
        cautare = cautare.filter(Utilaj.id != id_curent)
    if cautare.first():
        return None, f"Există deja un utilaj cu numărul de înmatriculare {nr}."

    return date_curate, None


# ---------- Lista ----------

@router.get("")
def lista_utilaje(
    request: Request,
    q: str = "",
    status: str = "",
    db: Session = Depends(get_db),
):
    interogare = db.query(Utilaj).options(joinedload(Utilaj.cartier))

    if q:
        text_cautat = f"%{q}%"
        interogare = interogare.filter(
            or_(
                Utilaj.denumire.ilike(text_cautat),
                Utilaj.marca.ilike(text_cautat),
                Utilaj.numar_inmatriculare.ilike(text_cautat),
            )
        )

    if status:
        interogare = interogare.filter(Utilaj.status == status)

    utilaje = interogare.order_by(Utilaj.id).all()

    return templates.TemplateResponse(
        request,
        "utilaje.html",
        {
            "utilaje": utilaje,
            "pagina": "utilaje",
            "q": q,
            "status_ales": status,
            "statusuri": STATUSURI,
        },
    )


# ---------- Adăugare ----------

@router.get("/nou")
def formular_utilaj_nou(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request,
        "utilaj_form.html",
        date_pentru_formular(db, {}, "Adaugă utilaj", "/utilaje/nou"),
    )


@router.post("/nou")
def salveaza_utilaj(
    request: Request,
    denumire: str = Form(...),
    tip: str = Form(...),
    marca: str = Form(...),
    model: str = Form(...),
    numar_inmatriculare: str = Form(...),
    combustibil: str = Form(...),
    status: str = Form(...),
    an_fabricatie: str = Form(""),
    kilometraj: str = Form("0"),
    data_ultima_revizie: str = Form(""),
    data_urmatoarea_revizie: str = Form(""),
    cartier_id: str = Form(""),
    db: Session = Depends(get_db),
):
    valori = {
        "denumire": denumire,
        "tip": tip,
        "marca": marca,
        "model": model,
        "numar_inmatriculare": numar_inmatriculare,
        "combustibil": combustibil,
        "status": status,
        "an_fabricatie": an_fabricatie,
        "kilometraj": kilometraj,
        "data_ultima_revizie": data_ultima_revizie,
        "data_urmatoarea_revizie": data_urmatoarea_revizie,
        "cartier_id": cartier_id,
    }

    date_curate, eroare = valideaza(db, valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "utilaj_form.html",
            date_pentru_formular(db, valori, "Adaugă utilaj", "/utilaje/nou", eroare),
            status_code=400,
        )

    db.add(Utilaj(**date_curate))
    db.commit()
    return RedirectResponse("/utilaje", status_code=303)


# ---------- Editare ----------

@router.get("/{utilaj_id}/editare")
def formular_editare(utilaj_id: int, request: Request, db: Session = Depends(get_db)):
    utilaj = db.get(Utilaj, utilaj_id)
    if utilaj is None:
        raise HTTPException(status_code=404, detail="Utilajul nu există")

    return templates.TemplateResponse(
        request,
        "utilaj_form.html",
        date_pentru_formular(
            db,
            valori_din_utilaj(utilaj),
            f"Editează utilaj #{utilaj.id}",
            f"/utilaje/{utilaj.id}/editare",
        ),
    )


@router.post("/{utilaj_id}/editare")
def salveaza_editare(
    utilaj_id: int,
    request: Request,
    denumire: str = Form(...),
    tip: str = Form(...),
    marca: str = Form(...),
    model: str = Form(...),
    numar_inmatriculare: str = Form(...),
    combustibil: str = Form(...),
    status: str = Form(...),
    an_fabricatie: str = Form(""),
    kilometraj: str = Form("0"),
    data_ultima_revizie: str = Form(""),
    data_urmatoarea_revizie: str = Form(""),
    cartier_id: str = Form(""),
    db: Session = Depends(get_db),
):
    utilaj = db.get(Utilaj, utilaj_id)
    if utilaj is None:
        raise HTTPException(status_code=404, detail="Utilajul nu există")

    valori = {
        "denumire": denumire,
        "tip": tip,
        "marca": marca,
        "model": model,
        "numar_inmatriculare": numar_inmatriculare,
        "combustibil": combustibil,
        "status": status,
        "an_fabricatie": an_fabricatie,
        "kilometraj": kilometraj,
        "data_ultima_revizie": data_ultima_revizie,
        "data_urmatoarea_revizie": data_urmatoarea_revizie,
        "cartier_id": cartier_id,
    }

    date_curate, eroare = valideaza(db, valori, id_curent=utilaj_id)

    if eroare:
        return templates.TemplateResponse(
            request,
            "utilaj_form.html",
            date_pentru_formular(
                db, valori, f"Editează utilaj #{utilaj_id}",
                f"/utilaje/{utilaj_id}/editare", eroare,
            ),
            status_code=400,
        )

    # Punem fiecare valoare nouă în obiectul din baza de date
    for camp, valoare in date_curate.items():
        setattr(utilaj, camp, valoare)
    db.commit()
    return RedirectResponse("/utilaje", status_code=303)

# ---------- Ștergere ----------

@router.post("/{utilaj_id}/sterge")
def sterge_utilaj(utilaj_id: int, db: Session = Depends(get_db)):
    utilaj = db.get(Utilaj, utilaj_id)
    if utilaj is None:
        raise HTTPException(status_code=404, detail="Utilajul nu există")

    # Angajații atribuiți rămân în baza de date, dar fără utilaj
    for angajat in utilaj.angajati:
        angajat.utilaj_id = None
        # Operațiunile care foloseau utilajul rămân, dar fără utilaj
    db.query(Operatiune).filter(Operatiune.utilaj_id == utilaj_id).update({"utilaj_id": None})
    db.delete(utilaj)
    db.commit()
    return RedirectResponse("/utilaje", status_code=303)