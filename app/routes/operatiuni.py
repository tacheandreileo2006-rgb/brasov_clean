from datetime import date, time
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Angajat, Cartier, Operatiune, Sesizare, Utilaj
from app.services.date_demo_operatiuni import TIPURI_OPERATIUNI
from app.services.simulare import LAT_MAX, LAT_MIN, LNG_MAX, LNG_MIN
from app.templating import templates

router = APIRouter(prefix="/operatiuni")

STATUSURI = ["Planificată", "În desfășurare", "Finalizată", "Anulată"]

# Tipurile la care are sens o cantitate de deșeuri
TIPURI_CU_CANTITATE = ("Colectare deșeuri", "Transport deșeuri")


# ---------- Funcții ajutătoare ----------

def date_pentru_formular(
    db: Session,
    valori: dict,
    titlu: str,
    actiune: str,
    eroare: Optional[str] = None,
) -> dict:
    return {
        "pagina": "operatiuni",
        "titlu": titlu,
        "actiune": actiune,
        "tipuri": TIPURI_OPERATIUNI,
        "statusuri": STATUSURI,
        "cartiere": db.query(Cartier).order_by(Cartier.nume).all(),
        "utilaje": db.query(Utilaj).order_by(Utilaj.id).all(),
        "angajati": db.query(Angajat).order_by(Angajat.nume, Angajat.prenume).all(),
        "valori": valori,
        "eroare": eroare,
    }


def valori_din_operatiune(o: Operatiune) -> dict:
    # Transformă o operațiune din baza de date în texte pentru câmpurile formularului
    return {
        "tip": o.tip,
        "status": o.status,
        "data": o.data.isoformat(),
        "ora_inceput": o.ora_inceput.strftime("%H:%M"),
        "ora_sfarsit": o.ora_sfarsit.strftime("%H:%M") if o.ora_sfarsit else "",
        "cartier_id": "" if o.cartier_id is None else str(o.cartier_id),
        "strada": o.strada,
        "latitudine": "" if o.latitudine is None else str(o.latitudine),
        "longitudine": "" if o.longitudine is None else str(o.longitudine),
        "utilaj_id": "" if o.utilaj_id is None else str(o.utilaj_id),
        "angajat_id": "" if o.angajat_id is None else str(o.angajat_id),
        "cantitate_deseuri_kg": "" if o.cantitate_deseuri_kg is None else str(o.cantitate_deseuri_kg),
        "observatii": o.observatii or "",
    }


def valideaza(valori: dict):
    # Returnează (date_curate, None) dacă totul e bine, sau (None, mesaj_eroare)
    try:
        data_op = date.fromisoformat(valori["data"])
        ora_inceput = time.fromisoformat(valori["ora_inceput"])
        ora_sfarsit = time.fromisoformat(valori["ora_sfarsit"]) if valori["ora_sfarsit"] else None
        id_cartier = int(valori["cartier_id"]) if valori["cartier_id"] else None
        id_utilaj = int(valori["utilaj_id"]) if valori["utilaj_id"] else None
        id_angajat = int(valori["angajat_id"]) if valori["angajat_id"] else None
        cantitate = (
            int(valori["cantitate_deseuri_kg"]) if valori["cantitate_deseuri_kg"] else None
        )
        lat = float(valori["latitudine"]) if valori["latitudine"].strip() else None
        lng = float(valori["longitudine"]) if valori["longitudine"].strip() else None
    except ValueError:
        return None, "Verifică data, orele și numerele introduse."

    if id_cartier is None:
        return None, "Alege cartierul."
    if ora_sfarsit is not None and ora_sfarsit <= ora_inceput:
        return None, "Ora de finalizare trebuie să fie după ora de început."
    if valori["status"] == "Finalizată" and ora_sfarsit is None:
        return None, "O operațiune finalizată trebuie să aibă ora de finalizare."
    if cantitate is not None:
        if cantitate < 0:
            return None, "Cantitatea de deșeuri nu poate fi negativă."
        if valori["tip"] not in TIPURI_CU_CANTITATE:
            return None, "Cantitatea de deșeuri se completează doar la colectare sau transport."

    # Locația: ori amândouă coordonatele, ori niciuna
    if (lat is None) != (lng is None):
        return None, "Completează și latitudinea, și longitudinea, sau lasă-le pe amândouă goale."
    if lat is not None and not (LAT_MIN <= lat <= LAT_MAX and LNG_MIN <= lng <= LNG_MAX):
        return None, "Locația este în afara zonei hărții Brașovului."

    date_curate = {
        "tip": valori["tip"],
        "status": valori["status"],
        "data": data_op,
        "ora_inceput": ora_inceput,
        "ora_sfarsit": ora_sfarsit,
        "cartier_id": id_cartier,
        "strada": valori["strada"].strip(),
        "latitudine": lat,
        "longitudine": lng,
        "utilaj_id": id_utilaj,
        "angajat_id": id_angajat,
        "cantitate_deseuri_kg": cantitate,
        "observatii": valori["observatii"].strip() or None,
    }
    return date_curate, None


# ---------- Lista ----------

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


# ---------- Adăugare ----------

@router.get("/nou")
def formular_operatiune_noua(request: Request, db: Session = Depends(get_db)):
    # Formularul pornește cu data de azi, ora 08:00 și statusul „Planificată"
    valori_initiale = {
        "data": date.today().isoformat(),
        "ora_inceput": "08:00",
        "status": "Planificată",
    }
    return templates.TemplateResponse(
        request,
        "operatiune_form.html",
        date_pentru_formular(db, valori_initiale, "Adaugă operațiune", "/operatiuni/nou"),
    )


@router.post("/nou")
def salveaza_operatiune(
    request: Request,
    tip: str = Form(...),
    status: str = Form(...),
    data: str = Form(...),
    ora_inceput: str = Form(...),
    strada: str = Form(...),
    ora_sfarsit: str = Form(""),
    cartier_id: str = Form(""),
    latitudine: str = Form(""),
    longitudine: str = Form(""),
    utilaj_id: str = Form(""),
    angajat_id: str = Form(""),
    cantitate_deseuri_kg: str = Form(""),
    observatii: str = Form(""),
    db: Session = Depends(get_db),
):
    valori = {
        "tip": tip,
        "status": status,
        "data": data,
        "ora_inceput": ora_inceput,
        "strada": strada,
        "ora_sfarsit": ora_sfarsit,
        "cartier_id": cartier_id,
        "latitudine": latitudine,
        "longitudine": longitudine,
        "utilaj_id": utilaj_id,
        "angajat_id": angajat_id,
        "cantitate_deseuri_kg": cantitate_deseuri_kg,
        "observatii": observatii,
    }

    date_curate, eroare = valideaza(valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "operatiune_form.html",
            date_pentru_formular(db, valori, "Adaugă operațiune", "/operatiuni/nou", eroare),
            status_code=400,
        )

    db.add(Operatiune(**date_curate))
    db.commit()
    return RedirectResponse("/operatiuni", status_code=303)


# ---------- Editare ----------

@router.get("/{operatiune_id}/editare")
def formular_editare(operatiune_id: int, request: Request, db: Session = Depends(get_db)):
    operatiune = db.get(Operatiune, operatiune_id)
    if operatiune is None:
        raise HTTPException(status_code=404, detail="Operațiunea nu există")

    return templates.TemplateResponse(
        request,
        "operatiune_form.html",
        date_pentru_formular(
            db,
            valori_din_operatiune(operatiune),
            f"Editează operațiunea #{operatiune.id}",
            f"/operatiuni/{operatiune.id}/editare",
        ),
    )


@router.post("/{operatiune_id}/editare")
def salveaza_editare(
    operatiune_id: int,
    request: Request,
    tip: str = Form(...),
    status: str = Form(...),
    data: str = Form(...),
    ora_inceput: str = Form(...),
    strada: str = Form(...),
    ora_sfarsit: str = Form(""),
    cartier_id: str = Form(""),
    latitudine: str = Form(""),
    longitudine: str = Form(""),
    utilaj_id: str = Form(""),
    angajat_id: str = Form(""),
    cantitate_deseuri_kg: str = Form(""),
    observatii: str = Form(""),
    db: Session = Depends(get_db),
):
    operatiune = db.get(Operatiune, operatiune_id)
    if operatiune is None:
        raise HTTPException(status_code=404, detail="Operațiunea nu există")

    valori = {
        "tip": tip,
        "status": status,
        "data": data,
        "ora_inceput": ora_inceput,
        "strada": strada,
        "ora_sfarsit": ora_sfarsit,
        "cartier_id": cartier_id,
        "latitudine": latitudine,
        "longitudine": longitudine,
        "utilaj_id": utilaj_id,
        "angajat_id": angajat_id,
        "cantitate_deseuri_kg": cantitate_deseuri_kg,
        "observatii": observatii,
    }

    date_curate, eroare = valideaza(valori)

    if eroare:
        return templates.TemplateResponse(
            request,
            "operatiune_form.html",
            date_pentru_formular(
                db, valori, f"Editează operațiunea #{operatiune_id}",
                f"/operatiuni/{operatiune_id}/editare", eroare,
            ),
            status_code=400,
        )

    for camp, valoare in date_curate.items():
        setattr(operatiune, camp, valoare)
    db.commit()
    return RedirectResponse("/operatiuni", status_code=303)


# ---------- Ștergere ----------

@router.post("/{operatiune_id}/sterge")
def sterge_operatiune(operatiune_id: int, db: Session = Depends(get_db)):
    operatiune = db.get(Operatiune, operatiune_id)
    if operatiune is None:
        raise HTTPException(status_code=404, detail="Operațiunea nu există")
        # Sesizările legate de operațiune rămân, dar fără operațiune asociată
    db.query(Sesizare).filter(Sesizare.operatiune_id == operatiune_id).update({"operatiune_id": None})
    db.delete(operatiune)
    db.commit()
    return RedirectResponse("/operatiuni", status_code=303)