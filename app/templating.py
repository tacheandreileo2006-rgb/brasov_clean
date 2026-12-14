from pathlib import Path

from fastapi.templating import Jinja2Templates

# Folderul "app"
BASE_DIR = Path(__file__).resolve().parent

# Obiectul care randează paginile HTML, folosit de toate rutele
templates = Jinja2Templates(directory=BASE_DIR / "templates")