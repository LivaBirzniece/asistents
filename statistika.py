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
sensoruVesture = {
    "temperatura": [],
    "mitrums": [],
    "gaisma": [],
    "skana": []
}

kvalitatesMerijumi = []

merijumuSkaits = 0

veiksmigieMerijumi = {
    "temperatura": 0,
    "mitrums": 0,
    "gaisma": 0,
    "skana": 0
}

aizvietotieMerijumi = {
    "temperatura": 0,
    "mitrums": 0,
    "gaisma": 0,
    "skana": 0
}

nederigieMerijumi = {
    "temperatura": 0,
    "mitrums": 0,
    "gaisma": 0,
    "skana": 0
}

problemuSkaits = {}

def uzkratSensoruDatus(dati, kvalitate, ieteikumi, datuKvalitate):

    global merijumuSkaits

    merijumuSkaits += 1

    for sensors in sensoruVesture:

        vertiba = dati.get(sensors)
        statuss = datuKvalitate.get(sensors)

        if statuss == "derigs":

            veiksmigieMerijumi[sensors] += 1

        elif statuss == "aizvietots":

            aizvietotieMerijumi[sensors] += 1

        else:

            nederigieMerijumi[sensors] += 1

        if vertiba is not None:

            sensoruVesture[sensors].append(vertiba)

    if kvalitate is not None:

        kvalitatesMerijumi.append(kvalitate)

        for ieteikums in ieteikumi:

            problemuSkaits[ieteikums] = (
                problemuSkaits.get(ieteikums, 0) + 1
            )

def iegutSensoruStatistiku(sensors):

    vertibas = sensoruVesture[sensors]

    if not vertibas:
        return None

    return {
        "min": round(min(vertibas), 1),
        "max": round(max(vertibas), 1),
        "videja": round(
            sum(vertibas) / len(vertibas), 1
        )
    }

def iegutVidejoKvalitati():

    if not kvalitatesMerijumi:
        return None

    return round(
        sum(kvalitatesMerijumi) /
        len(kvalitatesMerijumi), 1
    )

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
    "temperatura": deque(maxlen=60),   #deque tiek izmantots lai rinda saglabatos tikai pedejie 60 merijumi
    "mitrums": deque(maxlen=60),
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

    for sensors in ("temperatura", "mitrums",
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