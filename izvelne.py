import indikatori
import statistika


galvenaIzvelne = [
    "Macibu sesija",
    "Sensoru dati",
    "Vides kvalitate",
    "Statistika",
    "Iestatijumi"
]

apakssadalas = {
    "Macibu sesija": [
        "Atlikusais laiks",
        "Sakt macities",
        "Sakt pauzi",
        "Pauzet/Turpinat"
        "Apturet sesiju",
        "Atpakal"
    ],

    "Sensoru dati": [
        "Temperatura",
        "Mitrums",
        "Apgaismojums",
        "Troksnis",
        "Klatbutne",
        "Atpakal"
    ],

    "Vides kvalitate": [
        "Vertejums",
        "Ieteikumi",
        "Atpakal"
    ],

    "Statistika": [
        "Videja kvalitate",
        "Videja temp.",
        "Videjais mitrums",
        "Videja gaisma",
        "Videjais troksnis",
        "Merijumu skaits",
        "Bridinajumi",
        "Macibu laiks",
        "Pauzu laiks",
        "Sesiju skaits",
        "Atpakal"
    ],

    "Iestatijumi": [
        "Macibu ilgums",
        "Pauzes ilgums",
        "Atpakal"
    ]
}

aktivaisLimenis = "Galvena"
izveletaisIndekss = 0
aktivaisSkats = None

# Atgriež pašreizējās izvēlnes elementus
def iegutIzvelni():
    if aktivaisLimenis == "Galvena":
        return galvenaIzvelne

    return apakssadalas[aktivaisLimenis]


# Attēlo izvēlni uz LCD
def raditIzvelni():
    elementi = iegutIzvelni()

    pirmaRinda = ">" + elementi[izveletaisIndekss]

    if izveletaisIndekss + 1 < len(elementi):
        otraRinda = " " + elementi[izveletaisIndekss + 1]
    else:
        otraRinda = ""

    indikatori.raditLCD(pirmaRinda, otraRinda)


# Pārvietošanās pa izvēlni
def parvietoties(virziens):
    global izveletaisIndekss

    elementi = iegutIzvelni()

    izveletaisIndekss = (
        izveletaisIndekss + virziens
    ) % len(elementi)

    raditIzvelni()


# Izvēlētās sadaļas atvēršana
def apstiprinatIzveli():
    global aktivaisLimenis, izveletaisIndekss

    izvele = iegutIzvelni()[izveletaisIndekss]

    if aktivaisLimenis == "Galvena":
        aktivaisLimenis = izvele
        izveletaisIndekss = 0
        raditIzvelni()

    elif izvele == "Atpakal":
        aktivaisLimenis = "Galvena"
        izveletaisIndekss = 0
        raditIzvelni()

    else:
        return izvele

    return None

# Sensoru datu attēlošana
def raditSensoruDatus(dati):
    if aktivaisSkats == "Temperatura":
        vertiba = dati.get("temperatura")
        vieniba = " C"

    elif aktivaisSkats == "Mitrums":
        vertiba = dati.get("mitrums")
        vieniba = "%"

    elif aktivaisSkats == "Apgaismojums":
        vertiba = dati.get("gaisma")
        vieniba = ""

    elif aktivaisSkats == "Troksnis":
        vertiba = dati.get("skana")
        vieniba = ""

    elif aktivaisSkats == "Klatbutne":
        vertiba = dati.get("klatbutne")

        if vertiba is None:
            teksts = "Nav datu"
        elif vertiba:
            teksts = "Cilveks ir klat"
        else:
            teksts = "Nav klat"

        indikatori.raditLCD("Klatbutne", teksts)
        return

    else:
        return

    if vertiba is None:
        teksts = "Nav datu"
    else:
        teksts = str(vertiba) + vieniba

    indikatori.raditLCD(aktivaisSkats, teksts)


# Sensoru datu skata atvēršana
def atvertSensoruSkatu(izvele, dati):
    global aktivaisSkats

    aktivaisSkats = izvele
    raditSensoruDatus(dati)


# Atgriešanās izvēlnē
def aizvertSkatu():
    global aktivaisSkats

    aktivaisSkats = None
    raditIzvelni()


ieteikumaIndekss = 0


# Vides kvalitātes un ieteikumu attēlošana
def raditVidesDatus(kvalitate, ieteikumi):
    global ieteikumaIndekss

    if aktivaisSkats == "Vertejums":

        if kvalitate is None:
            teksts = "Nav datu"
        else:
            teksts = str(kvalitate) + "%"

        indikatori.raditLCD("Vides kvalitate", teksts)

    elif aktivaisSkats == "Ieteikumi":

        if not ieteikumi:
            indikatori.raditLCD("Ieteikumi", "Viss kartiba!")
            return

        isiIeteikumi = {
            "Telpā ir pārāk auksts": "Parak auksts",
            "Telpā ir pārāk silts": "Parak silts",
            "Gaiss ir pārāk sauss": "Parak sauss",
            "Pārāk augsts gaisa mitrums": "Parak mitrs",
            "Uzlabot apgaismojumu": "Parak tumss",
            "Samazināt apkārtējo troksni": "Parak skali",
            "Nav pieejami visi sensoru dati": "Trukst datu"
        }

        ieteikumaIndekss %= len(ieteikumi)

        ieteikums = ieteikumi[ieteikumaIndekss]

        teksts = isiIeteikumi.get(ieteikums, ieteikums)

        indikatori.raditLCD(
            f"Ieteikums {ieteikumaIndekss + 1}/{len(ieteikumi)}",
            teksts
        )


# Vides kvalitātes skata atvēršana
def atvertVidesSkatu(izvele, kvalitate, ieteikumi):
    global aktivaisSkats, ieteikumaIndekss

    aktivaisSkats = izvele
    ieteikumaIndekss = 0

    raditVidesDatus(kvalitate, ieteikumi)


# Ieteikumu pārslēgšana
def parslēgtIeteikumu(virziens, kvalitate, ieteikumi):
    global ieteikumaIndekss

    if ieteikumi:
        ieteikumaIndekss = (
            ieteikumaIndekss + virziens
        ) % len(ieteikumi)

        raditVidesDatus(kvalitate, ieteikumi)

# Atlikušā laika attēlošana
def raditTaimeri(atlikusaisLaiks, aktivs, pauze,
                 automatiskaPauze, manualaPauze=False):

    if aktivaisSkats != "Atlikusais laiks":
        return

    minutes = atlikusaisLaiks // 60
    sekundes = atlikusaisLaiks % 60

    laiks = f"{minutes:02d}:{sekundes:02d}"

    if manualaPauze:
        statuss = "MANUALA PAUZE"

    elif automatiskaPauze:
        statuss = "AUTO PAUZE"

    elif not aktivs:
        statuss = "Nav aktivs"

    elif pauze:
        statuss = "ATPUTAS PAUZE"

    else:
        statuss = "MACIBU SESIJA"

    indikatori.raditLCD(statuss, "Laiks: " + laiks)


# Taimera skata atvēršana
def atvertTaimeraSkatu():
    global aktivaisSkats

    aktivaisSkats = "Atlikusais laiks"

iestatijumaVertiba = 0


# Iestatījuma atvēršana
def atvertIestatijumu(izvele, ilgums):
    global aktivaisSkats, iestatijumaVertiba

    aktivaisSkats = izvele
    iestatijumaVertiba = ilgums // 60

    raditIestatijumu()


# Iestatījuma attēlošana
def raditIestatijumu():
    indikatori.raditLCD(
        aktivaisSkats,
        f"< {iestatijumaVertiba} min >"
    )


# Iestatījuma vērtības mainīšana
def mainitIestatijumu(virziens):
    global iestatijumaVertiba

    iestatijumaVertiba += virziens

    iestatijumaVertiba = max(
        1, min(99, iestatijumaVertiba)
    )

    raditIestatijumu()

# Statistikas attēlošana
def raditStatistiku():

    dati = statistika.iegutStatistiku()

    sensoruSkati = {
        "Videja temp.": ("temperatura", " C"),
        "Videjais mitrums": ("mitrums", "%"),
        "Videja gaisma": ("gaisma", " ADC"),
        "Videjais troksnis": ("skana", " ADC")
    }

    if aktivaisSkats == "Macibu laiks":

        teksts = statistika.formatetLaiku(
            dati["macibuLaiks"]
        )

    elif aktivaisSkats == "Pauzu laiks":

        teksts = statistika.formatetLaiku(
            dati["pauzuLaiks"]
        )

    elif aktivaisSkats == "Sesiju skaits":

        teksts = str(dati["sesijuSkaits"])

    elif aktivaisSkats == "Videja kvalitate":

        vertiba = statistika.iegutVidejoKvalitati()

        if vertiba is None:
            teksts = "Nav datu"
        else:
            teksts = f"{vertiba}%"

    elif aktivaisSkats in sensoruSkati:

        sensors, vieniba = sensoruSkati[aktivaisSkats]

        rezultats = statistika.iegutSensoruStatistiku(
            sensors
        )

        if rezultats is None:
            teksts = "Nav datu"
        else:
            teksts = f"{rezultats['videja']}{vieniba}"

    elif aktivaisSkats == "Merijumu skaits":

        teksts = str(statistika.merijumuSkaits)

    elif aktivaisSkats == "Bridinajumi":

        teksts = str(
            statistika.iegutBridinajumuSkaitu()
        )

    else:
        return

    indikatori.raditLCD(
        aktivaisSkats,
        teksts
    )
# Statistikas skata atvēršana
def atvertStatistikasSkatu(izvele):
    global aktivaisSkats

    aktivaisSkats = izvele

    raditStatistiku()