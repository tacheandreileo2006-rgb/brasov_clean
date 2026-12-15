from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session, joinedload, selectinload

from app.database import get_db
from app.models import Operatiune, PunctColectare, Sesizare, Utilaj
from app.services.simulare import pas_simulare, reseteaza_umplere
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


def puncte_ca_lista(db: Session) -> list:
    puncte = (
        db.query(PunctColectare)
        .options(joinedload(PunctColectare.cartier))
        .order_by(PunctColectare.id)
        .all()
    )

    rezultat = []
    for p in puncte:
        rezultat.append(
            {
                "id": p.id,
                "adresa": p.adresa,
                "zona": p.cartier.nume if p.cartier else "—",
                "tip": p.tip_colectare,
                "containere": p.numar_containere,
                "capacitate": p.capacitate_totala_l,
                "grad": p.grad_umplere,
                "nivel": p.nivel,
                "ultima": p.ultima_colectare.strftime("%d.%m.%Y") if p.ultima_colectare else "—",
                "urmatoarea": p.urmatoarea_colectare.strftime("%d.%m.%Y") if p.urmatoarea_colectare else "—",
                "stare": p.stare,
                "observatii": p.observatii or "—",
                "lat": p.latitudine,
                "lng": p.longitudine,
            }
        )
    return rezultat


def operatiuni_ca_lista(db: Session) -> list:
    # Doar operațiunile care au o locație
    operatiuni = (
        db.query(Operatiune)
        .options(
            joinedload(Operatiune.cartier),
            joinedload(Operatiune.utilaj),
            joinedload(Operatiune.angajat),
        )
        .filter(Operatiune.latitudine.isnot(None), Operatiune.longitudine.isnot(None))
        .order_by(Operatiune.data, Operatiune.ora_inceput)
        .all()
    )

    rezultat = []
    for o in operatiuni:
        ore = o.ora_inceput.strftime("%H:%M")
        if o.ora_sfarsit:
            ore += " – " + o.ora_sfarsit.strftime("%H:%M")

        rezultat.append(
            {
                "id": o.id,
                "tip": o.tip,
                "data_iso": o.data.isoformat(),
                "data": o.data.strftime("%d.%m.%Y"),
                "ore": ore,
                "zona": o.cartier.nume if o.cartier else "—",
                "strada": o.strada,
                "utilaj": o.utilaj.numar_inmatriculare if o.utilaj else "—",
                "responsabil": f"{o.angajat.prenume} {o.angajat.nume}" if o.angajat else "—",
                "status": o.status,
                "cantitate": f"{o.cantitate_deseuri_kg} kg" if o.cantitate_deseuri_kg else "—",
                "observatii": o.observatii or "—",
                "lat": o.latitudine,
                "lng": o.longitudine,
            }
        )
    return rezultat


def sesizari_ca_lista(db: Session) -> list:
    # Doar sesizările care au o locație
    sesizari = (
        db.query(Sesizare)
        .options(joinedload(Sesizare.cartier), joinedload(Sesizare.operatiune))
        .filter(Sesizare.latitudine.isnot(None), Sesizare.longitudine.isnot(None))
        .order_by(Sesizare.data, Sesizare.id)
        .all()
    )

    rezultat = []
    for s in sesizari:
        rezultat.append(
            {
                "id": s.id,
                "data": s.data.strftime("%d.%m.%Y"),
                "tip": s.tip,
                "adresa": s.adresa,
                "zona": s.cartier.nume if s.cartier else "—",
                "descriere": s.descriere,
                "prioritate": s.prioritate,
                "status": s.status,
                "operatiune": f"#{s.operatiune.id} · {s.operatiune.tip}" if s.operatiune else "—",
                "lat": s.latitudine,
                "lng": s.longitudine,
            }
        )
    return rezultat


def date_harta(db: Session) -> dict:
    # Tot ce are nevoie harta: utilaje, puncte, operațiuni și sesizări
    return {
        "utilaje": utilaje_ca_lista(db),
        "puncte": puncte_ca_lista(db),
        "operatiuni": operatiuni_ca_lista(db),
        "sesizari": sesizari_ca_lista(db),
    }


@router.get("")
def pagina_harta(request: Request):
    return templates.TemplateResponse(request, "harta.html", {"pagina": "harta"})


@router.get("/date.json")
def date_pe_harta(db: Session = Depends(get_db)):
    return date_harta(db)


@router.post("/simulare/pas")
def un_pas_de_simulare(db: Session = Depends(get_db)):
    # Mută utilajele, umple punctele, apoi trimite noile date înapoi la hartă
    pas_simulare(db)
    return date_harta(db)


@router.post("/simulare/reset-umplere")
def reset_umplere(db: Session = Depends(get_db)):
    reseteaza_umplere(db)
    return date_harta(db)