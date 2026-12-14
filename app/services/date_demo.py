from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.models import Cartier, Utilaj, Angajat

# Poziții DEMO de pornire (latitudine, longitudine), în jurul centrului Brașovului.
# Sunt aproximative și fictive, nu provin de la un GPS real.
POZITII_DEMO = [
    (45.6440, 25.5900),
    (45.6481, 25.6012),
    (45.6379, 25.5776),
    (45.6552, 25.5921),
    (45.6330, 25.6034),
    (45.6610, 25.5700),
    (45.6290, 25.5870),
    (45.6465, 25.6180),
    (45.6700, 25.6000),
    (45.6405, 25.5600),
]


def populeaza_date_demo(db: Session) -> None:
    # Dacă există deja cartiere, înseamnă că datele DEMO au fost deja puse
    if db.query(Cartier).count() > 0:
        return

    # ---------- Cartiere ----------
    nume_cartiere = [
        "Astra", "Noua", "Tractorul", "Bartolomeu", "Centrul Vechi",
        "Schei", "Răcădău", "Florilor", "Scriitorilor", "Triaj",
    ]
    cartiere = []
    for nume in nume_cartiere:
        cartiere.append(Cartier(nume=nume))

    # ---------- Utilaje ----------
    tipuri = [
        "Mașină de colectare",
        "Mașină de spălat străzi",
        "Mașină de măturat",
        "Autospecială de transport",
        "Alt utilaj",
    ]
    utilaje = []
    for i in range(10):
        tip = tipuri[i % 5]

        if i < 7:
            status = "În activitate"
        elif i < 9:
            status = "În mentenanță"
        else:
            status = "Disponibil"

        ultima_revizie = date(2026, 6, 1) + timedelta(days=i * 10)
        lat, lng = POZITII_DEMO[i]

        utilaj = Utilaj(
            denumire=f"{tip} #{i + 1} (DEMO)",
            tip=tip,
            marca="MarcaDemo",
            model=f"Model-{i + 1}",
            an_fabricatie=2015 + i % 8,
            numar_inmatriculare=f"BV-DEMO-{i + 1:02d}",
            combustibil="Motorină",
            kilometraj=20000 + i * 7500,
            status=status,
            data_ultima_revizie=ultima_revizie,
            data_urmatoarea_revizie=ultima_revizie + timedelta(days=180),
            latitudine=lat,
            longitudine=lng,
            ultima_actualizare_pozitie=datetime.now(),
            cartier=cartiere[i],
        )
        utilaje.append(utilaj)

    # ---------- Angajați ----------
    prenume = ["Ion", "Maria", "Vasile", "Elena", "Mihai",
               "Ana", "Daniel", "Ioana", "Paul", "Laura"]
    nume_familie = ["Popescu", "Ionescu", "Dumitru", "Stan", "Georgescu",
                    "Marin", "Lazar", "Toma", "Radu", "Munteanu"]
    angajati = []
    for i in range(20):
        sofer = i < 10

        angajat = Angajat(
            nume=nume_familie[(i + i // 10) % 10],
            prenume=prenume[i % 10],
            functie="Șofer" if sofer else "Operator",
            telefon=f"0700 000 {i + 1:03d}",
            email=f"demo{i + 1}@exemplu.test",
            data_angajarii=date(2018, 1, 1) + timedelta(days=i * 120),
            are_permis=sofer,
            categorie_permis="C" if sofer else None,
            status="Activ" if i < 14 else "În concediu",
            program_lucru="06:00-14:00" if i % 2 == 0 else "14:00-22:00",
            utilaj=utilaje[i % 10],
        )
        angajati.append(angajat)

    # ---------- Salvare în baza de date ----------
    db.add_all(cartiere + utilaje + angajati)
    db.commit()