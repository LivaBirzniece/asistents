import time
from collections import deque

macibuLaiks = 0.0
pauzuLaiks = 0.0
sesijuSkaits = 0

ieprieksejaisLaiks = time.monotonic()
ieprieksejaisStatuss = "Neaktivs"


# Faktiskā laika uzskaite
def atjaunotStatistiku(aktivs, pauze, automatiskaPauze, manualaPauze=False):
    global macibuLaiks, pauzuLaiks
    global ieprieksejaisLaiks, ieprieksejaisStatuss

    tagad = time.monotonic()
    starpiba = tagad - ieprieksejaisLaiks

    # Pagājušo laiku pieskaita darbībai, kas bija aktīva intervāla sākumā.
    if ieprieksejaisStatuss == "Macibas":
        macibuLaiks += starpiba

    elif ieprieksejaisStatuss == "Pauze":
        pauzuLaiks += starpiba

    if manualaPauze:
        ieprieksejaisStatuss = "ManualaPauze"

    elif automatiskaPauze:
        ieprieksejaisStatuss = "Prombutne"

    elif not aktivs:
        ieprieksejaisStatuss = "Neaktivs"

    elif pauze:
        ieprieksejaisStatuss = "Pauze"

    else:
        ieprieksejaisStatuss = "Macibas"

    ieprieksejaisLaiks = tagad


# Pabeigtas mācību sesijas reģistrēšana
def pabeigtSesiju():
    global sesijuSkaits

    sesijuSkaits += 1


# Statistikas iegūšana
def iegutStatistiku():
    return {
        "macibuLaiks": int(macibuLaiks),
        "pauzuLaiks": int(pauzuLaiks),
        "sesijuSkaits": sesijuSkaits
    }


# Laika formatēšana
def formatetLaiku(sekundes):
    stundas = sekundes // 3600
    minutes = (sekundes % 3600) // 60
    sekundes = sekundes % 60

    return f"{stundas:02d}:{minutes:02d}:{sekundes:02d}"

# Sensoru datu statistika
# Visam darbības laikam pietiek ar kopsummu, skaitu un galējām vērtībām.
sensoruKopsavilkumi = {
    sensors: {"min": float("inf"), "max": float("-inf"), "summa": 0, "skaits": 0}
    for sensors in ("temperatura", "gaisma", "skana")
}
kvalitatesSumma = 0
kvalitatesSkaits = 0

merijumuSkaits = 0

veiksmigieMerijumi = {
    "temperatura": 0,
    "gaisma": 0,
    "skana": 0
}

aizvietotieMerijumi = {
    "temperatura": 0,
    "gaisma": 0,
    "skana": 0
}

nederigieMerijumi = {
    "temperatura": 0,
    "gaisma": 0,
    "skana": 0
}

problemuSkaits = {}

def uzkratSensoruDatus(dati, kvalitate, ieteikumi, datuKvalitate):

    global merijumuSkaits, kvalitatesSumma, kvalitatesSkaits

    merijumuSkaits += 1

    for sensors, datiParSensoru in sensoruKopsavilkumi.items():

        vertiba = dati.get(sensors)
        statuss = datuKvalitate.get(sensors)

        if statuss == "derigs":

            veiksmigieMerijumi[sensors] += 1

        elif statuss == "aizvietots":

            aizvietotieMerijumi[sensors] += 1

        else:

            nederigieMerijumi[sensors] += 1

        if vertiba is not None:

            datiParSensoru["min"] = min(datiParSensoru["min"], vertiba)
            datiParSensoru["max"] = max(datiParSensoru["max"], vertiba)
            datiParSensoru["summa"] += vertiba
            datiParSensoru["skaits"] += 1

    if kvalitate is not None:

        kvalitatesSumma += kvalitate
        kvalitatesSkaits += 1

        for ieteikums in ieteikumi:

            problemuSkaits[ieteikums] = (
                problemuSkaits.get(ieteikums, 0) + 1
            )

def iegutSensoruStatistiku(sensors):

    dati = sensoruKopsavilkumi[sensors]
    if not dati["skaits"]:
        return None

    return {
        "min": round(dati["min"], 1),
        "max": round(dati["max"], 1),
        "videja": round(dati["summa"] / dati["skaits"], 1)
    }


def iegutVidejoKvalitati():
    if not kvalitatesSkaits:
        return None
    return round(kvalitatesSumma / kvalitatesSkaits, 1)

def iegutDatuKvalitati(sensors):

    if merijumuSkaits == 0:
        return None

    return round(
        veiksmigieMerijumi[sensors] /
        merijumuSkaits * 100, 1
    )
def iegutMerijumuStatistiku(sensors):

    return {
        "derigi": veiksmigieMerijumi[sensors],
        "aizvietoti": aizvietotieMerijumi[sensors],
        "nederigi": nederigieMerijumi[sensors]
    }
# Grafiku datu vēsture
grafikuVesture = {
    "temperatura": deque(maxlen=60),  # Rindā saglabā tikai pēdējos 60 mērījumus.
    "gaisma": deque(maxlen=60),
    "skana": deque(maxlen=60),
    "kvalitate": deque(maxlen=60)
}


def uzkratGrafikuDatus(
    sakotnejieDati,
    apstradatieDati,
    kvalitate,
    videjaKvalitate
):

    for sensors in ("temperatura",
                    "gaisma", "skana"):

        grafikuVesture[sensors].append((
            sakotnejieDati.get(sensors),
            apstradatieDati.get(sensors)
        ))

    grafikuVesture["kvalitate"].append((
        kvalitate,
        videjaKvalitate
    ))


def iegutGrafikuDatus(sensors):
    return list(grafikuVesture[sensors])

# Kritisko brīdinājumu statistika
kritiskieBridinajumi = {}


def registretBridinajumu(problema):

    kritiskieBridinajumi[problema] = (
        kritiskieBridinajumi.get(problema, 0) + 1
    )


def iegutBridinajumuSkaitu():

    return sum(kritiskieBridinajumi.values())