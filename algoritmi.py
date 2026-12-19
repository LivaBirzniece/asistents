from config import *
import math


def analizetVidi(dati):

    kvalitate = 100
    ieteikumi = []

    temperatura = dati["temperatura"]
    gaisma = dati["gaisma"]
    skana = dati["skana"]

    if None in (temperatura, gaisma, skana):
        return None, ["Nav pieejami visi sensoru dati"]

    # Temperatūras pārbaude
    if temperatura < 20:
        kvalitate -= 100/3
        ieteikumi.append("Telpā ir pārāk auksts")

    elif temperatura > 24:
        kvalitate -= 100/3
        ieteikumi.append("Telpā ir pārāk silts")


    # Apgaismojuma pārbaude
    if gaisma < 40:
        kvalitate -= 100/3
        ieteikumi.append("Uzlabot apgaismojumu")

    # Trokšņa pārbaude
    if skana > 60:
        kvalitate -= 100/3
        ieteikumi.append("Samazināt apkārtējo troksni")

    return round(kvalitate), ieteikumi

# Datu izlīdzināšanas algoritms
# samazina straujas sensoru vertibu svarstibas, izmantojot ieprieksejo un jaunako merijumu
def izlidzinasana(a, b, delta=0.5):

    if a is None:
        return b

    if b is None:
        return a

    c = b - (b - a) * delta

    return c

# Izejas signāla izstrāde pēc uzkrātām vērtībām
def slidosaisVidejais(masivs, vertiba, n=5):

    if vertiba is None:
        return None

    masivs.append(vertiba)

    if len(masivs) > n:
        masivs.pop(0)

    videjais = sum(masivs) / len(masivs)

    return videjais

# Kritisko vides apstākļu noteikšana
def noteiktKritiskosApstaklus(dati):

    problemas = []

    temperatura = dati.get("temperatura")
    gaisma = dati.get("gaisma")
    skana = dati.get("skana")

    if temperatura is not None:

        if temperatura < KRITISKA_TEMP_MIN:
            problemas.append("Zema temp.")

        elif temperatura > KRITISKA_TEMP_MAX:
            problemas.append("Augsta temp.")

    if gaisma is not None:

        if gaisma < KRITISKA_GAISMA_MIN:
            problemas.append("Parak tumss")

    if skana is not None:

        if skana > KRITISKA_SKANA_MAX:
            problemas.append("Liels troksnis")

    return problemas

#----- algoritms nederigam vertibam
# Pēdējās derīgās sensoru vērtības
pedejasDerigasVertibas = {}

# Secīgo nederīgo mērījumu skaits
nederigieMerijumi = {}

# Pieļaujamās sensoru vērtību robežas
sensoruRobežas = {
    "temperatura": (-40, 100),
    "gaisma": (0, 100),
    "skana": (0, 100)
}


def validetSensoruDatus(dati):

    labotieDati = dati.copy()
    datuKvalitate = {}

    for sensors, robezas in sensoruRobežas.items():

        vertiba = dati.get(sensors)
        minimums, maksimums = robezas

        try:
            if isinstance(vertiba, bool):
                raise ValueError

            vertiba = float(vertiba) #=megina skaitli parveidot par skaitli

            if not math.isfinite(vertiba):
                raise ValueError

            if not minimums <= vertiba <= maksimums:
                raise ValueError

            pedejasDerigasVertibas[sensors] = vertiba
            nederigieMerijumi[sensors] = 0

            labotieDati[sensors] = vertiba
            datuKvalitate[sensors] = "derigs"

        except (ValueError, TypeError, OverflowError):

            nederigieMerijumi[sensors] = (
                nederigieMerijumi.get(sensors, 0) + 1
            )

            if (
                sensors in pedejasDerigasVertibas
                and nederigieMerijumi[sensors] <= 3
            ):

                labotieDati[sensors] = (
                    pedejasDerigasVertibas[sensors]
                )

                datuKvalitate[sensors] = "aizvietots"

            else:

                labotieDati[sensors] = None
                datuKvalitate[sensors] = "nederigs"

    return labotieDati, datuKvalitate