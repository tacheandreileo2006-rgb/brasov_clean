from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Angajat, Operatiune, Utilaj
from app.templating import templates

# Toate rutele din acest fișier încep cu /angajati
router = APIRouter(prefix="/angajati")

STATUSURI = ["Activ", "În concediu", "Inactiv"]
FUNCTII = ["Șofer", "Operator", "Muncitor", "Dispecer", "Administrator"]
CATEGORII_PERMIS = ["B", "C", "CE", "D"]


# ---------- Funcții ajutătoare ----------

def date_pentru_formular(
    db: Session,
    valori: dict,
    titlu: str,
    actiune: str,
    eroare: Optional[str] = None,
) -> dict:
    return {
        "pagina": "angajati",
        "titlu": titlu,
        "actiune": actiune,
        "functii": FUNCTII,
        "statusuri": STATUSURI,
        "categorii_permis": CATEGORII_PERMIS,
        "utilaje": db.query(Utilaj).order_by(Utilaj.id).all(),
        "valori": valori,
        "eroare": eroare,
    }


def valori_din_angajat(a: Angajat) -> dict:
    # Transformă un angajat din baza de date în texte pentru câmpurile formularului
    return {
        "nume": a.nume,
        "prenume": a.prenume,
        "functie": a.functie,
        "telefon": a.telefon or "",
        "email": a.email or "",
        "data_angajarii": a.data_angajarii.isoformat() if a.data_angajarii else "",
        "are_permis": "on" if a.are_permis else "",
        "categorie_permis": a.categorie_permis or "",
        "status": a.status,
        "program_lucru": a.program_lucru or "",
        "utilaj_id": "" if a.utilaj_id is None else str(a.utilaj_id),
    }


def valideaza(valori: dict):
    # Returnează (date_curate, None) dacă totul e bine, sau (None, mesaj_eroare)
    try:
        data_angajarii = (
            date.fromisoformat(valori["data_angajarii"]) if valori["data_angajarii"] else None
        )
        utilaj_id = int(valori["utilaj_id"]) if valori["utilaj_id"] else None
    except ValueError:
        return None, "Verifică data și utilajul ales."

    are_permis = valori["are_permis"] == "on"
    categorie = valori["categorie_permis"]
    if are_permis and not categorie:
        return None, "Ai bifat permisul de conducere, alege și categoria."

    email = valori["email"].strip()
    if email and "@" not in email:
        return None, "Adresa de email nu pare corectă (lipsește @)."

    date_curate = {
        "nume": valori["nume"].strip(),
        "prenume": valori["prenume"].strip(),
        "functie": valori["functie"],
        "telefon": valori["telefon"].strip() or None,
        "email": email or None,
        "data_angajarii": data_angajarii,
        "are_permis": are_permis,
        "categorie_permis": categorie if are_permis else None,
        "status": valori["status"],
        "program_lucru": valori["program_lucru"].strip() or None,
        "utilaj_id": utilaj_id,
    }
    return date_curate, None


# ---------- Lista ----------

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


# ---------- Adăugare ----------

@router.get("/nou")
def formular_angajat_nou(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request,
        "angajat_form.html",
        date_pentru_formular(db, {}, "Adaugă angajat", "/angajati/nou"),
    )


@router.post("/nou")
def salveaza_angajat(
    request: Request,
    nume: str = Form(...),
    prenume: str = Form(...),
    functie: str = Form(...),
    status: str = Form(...),
    telefon: str = Form(""),
    email: str = Form(""),
    data_angajarii: str = Form(""),
    are_permis: str = Form(""),
    categorie_permis: str = Form(""),
    program_lucru: str = Form(""),
    utilaj_id: str = Form(""),
    db: Session = Depends(get_db),
):
    valori = {
        "nume": nume,
        "prenume": prenume,
        "functie": functie,
        "status": status,
        "telefon": telefon,
        "email": email,
        "data_angajarii": data_angajarii,
        "are_permis": are_permis,
        "categorie_permis": categorie_permis,
        "program_lucru": program_lucru,
        "utilaj_id": utilaj_id,
    }

    date_curate, eroare = valideaza(valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "angajat_form.html",
            date_pentru_formular(db, valori, "Adaugă angajat", "/angajati/nou", eroare),
            status_code=400,
        )

    db.add(Angajat(**date_curate))
    db.commit()
    return RedirectResponse("/angajati", status_code=303)


# ---------- Editare ----------

@router.get("/{angajat_id}/editare")
def formular_editare(angajat_id: int, request: Request, db: Session = Depends(get_db)):
    angajat = db.get(Angajat, angajat_id)
    if angajat is None:
        raise HTTPException(status_code=404, detail="Angajatul nu există")

    return templates.TemplateResponse(
        request,
        "angajat_form.html",
        date_pentru_formular(
            db,
            valori_din_angajat(angajat),
            f"Editează angajat #{angajat.id}",
            f"/angajati/{angajat.id}/editare",
        ),
    )


@router.post("/{angajat_id}/editare")
def salveaza_editare(
    angajat_id: int,
    request: Request,
    nume: str = Form(...),
    prenume: str = Form(...),
    functie: str = Form(...),
    status: str = Form(...),
    telefon: str = Form(""),
    email: str = Form(""),
    data_angajarii: str = Form(""),
    are_permis: str = Form(""),
    categorie_permis: str = Form(""),
    program_lucru: str = Form(""),
    utilaj_id: str = Form(""),
    db: Session = Depends(get_db),
):
    angajat = db.get(Angajat, angajat_id)
    if angajat is None:
        raise HTTPException(status_code=404, detail="Angajatul nu există")

    valori = {
        "nume": nume,
        "prenume": prenume,
        "functie": functie,
        "status": status,
        "telefon": telefon,
        "email": email,
        "data_angajarii": data_angajarii,
        "are_permis": are_permis,
        "categorie_permis": categorie_permis,
        "program_lucru": program_lucru,
        "utilaj_id": utilaj_id,
    }

    date_curate, eroare = valideaza(valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "angajat_form.html",
            date_pentru_formular(
                db, valori, f"Editează angajat #{angajat_id}",
                f"/angajati/{angajat_id}/editare", eroare,
            ),
            status_code=400,
        )

    for camp, valoare in date_curate.items():
        setattr(angajat, camp, valoare)
    db.commit()
    return RedirectResponse("/angajati", status_code=303)

# ---------- Ștergere ----------

@router.post("/{angajat_id}/sterge")
def sterge_angajat(angajat_id: int, db: Session = Depends(get_db)):
    angajat = db.get(Angajat, angajat_id)
    if angajat is None:
        raise HTTPException(status_code=404, detail="Angajatul nu există")
        # Operațiunile conduse de angajat rămân, dar fără responsabil
    db.query(Operatiune).filter(Operatiune.angajat_id == angajat_id).update({"angajat_id": None})
    db.delete(angajat)
    db.commit()
    return RedirectResponse("/angajati", status_code=303)