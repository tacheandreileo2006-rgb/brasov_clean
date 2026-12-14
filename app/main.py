from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine, get_db
from app.models import Angajat, PunctColectare, Utilaj
from app.routes import angajati, harta, puncte, utilaje
from app.services.date_demo import populeaza_date_demo
from app.services.date_demo_puncte import populeaza_puncte_demo
from app.templating import templates

# Folderul în care se află acest fișier (adică folderul "app")
BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Codul de aici rulează O SINGURĂ DATĂ, la pornirea serverului
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        populeaza_date_demo(db)
        populeaza_puncte_demo(db)
    yield


app = FastAPI(title="Brașov Clean Management", lifespan=lifespan)

# Fișierele statice (CSS, JS, imagini)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

# Atașăm rutele din fiecare modul
app.include_router(utilaje.router)
app.include_router(angajati.router)
app.include_router(harta.router)
app.include_router(puncte.router)


@app.get("/")
def dashboard(request: Request, db: Session = Depends(get_db)):
    total_utilaje = db.query(Utilaj).count()
    utilaje_active = db.query(Utilaj).filter(Utilaj.status == "În activitate").count()
    utilaje_mentenanta = db.query(Utilaj).filter(Utilaj.status == "În mentenanță").count()
    total_angajati = db.query(Angajat).count()
    angajati_activi = db.query(Angajat).filter(Angajat.status == "Activ").count()
    total_puncte = db.query(PunctColectare).count()

    carduri = [
        {"titlu": "Total utilaje", "valoare": total_utilaje, "culoare": "dark"},
        {"titlu": "Utilaje active", "valoare": utilaje_active, "culoare": "success"},
        {"titlu": "Utilaje în mentenanță", "valoare": utilaje_mentenanta, "culoare": "warning"},
        {"titlu": "Total angajați", "valoare": total_angajati, "culoare": "dark"},
        {"titlu": "Angajați în activitate", "valoare": angajati_activi, "culoare": "success"},
        {"titlu": "Puncte de colectare", "valoare": total_puncte, "culoare": "primary"},
        {"titlu": "Operațiuni efectuate azi", "valoare": "—", "culoare": "secondary"},
        {"titlu": "Operațiuni planificate", "valoare": "—", "culoare": "secondary"},
        {"titlu": "Sesizări cetățeni", "valoare": "—", "culoare": "secondary"},
    ]
    return templates.TemplateResponse(
        request, "dashboard.html", {"carduri": carduri, "pagina": "dashboard"}
    )