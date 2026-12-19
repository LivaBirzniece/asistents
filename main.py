import math
import time
import tkinter as tk
from tkinter import ttk
import threading
import queue
from config import *

import sensori
import algoritmi
import indikatori
import kamera
import vadiba
import izvelne
import statistika
import grafiki
import gui
import db
import iestatijumi

if not TEST_MODE:
    import RPi.GPIO as GPIO

lokalieIestatijumi = iestatijumi.nolasitIestatijumus()
# Klātbūtnes mainīgie
klatbutne = None
prombutnesSakums = None
automatiskaPauze = False
manualaPauze = False
manualaisAtlikums = 0.0
saglabataisLaiks = 0

ieprieksejaisTouch = False

# Taimera mainīgie
macibuIlgums = lokalieIestatijumi.get(
    "macibu_ilgums", MACIBU_LAIKS
)
pauzesIlgums = lokalieIestatijumi.get(
    "pauzes_ilgums", PAUZES_LAIKS
)

atlikusaisLaiks = macibuIlgums
aktivs = False
pauze = False

taimeraUzdevums = None
beiguLaiks = None

# Sensoru dati
pedejieDati = {}
pedejaKvalitate = None
pedejieIeteikumi = []

# Paziņojumi
pazinojumaUzdevums = None

# Datu apstrāde
izlidzinatieDati = {}
kvalitatesVesture = []

# Fiziskā poga
ieprieksejaPoga = False

# Kritisko apstākļu uzskaite
kritiskoMerijumuSkaits = {}
pedejieBridinajumi = {}

taimeraSkana = lokalieIestatijumi.get(
    "taimera_skana", TAIMERA_SKANA
)
videsBridinajumi = lokalieIestatijumi.get(
    "vides_bridinajumi", VIDES_BRIDINAJUMI
)
bridinajumuSkana = lokalieIestatijumi.get(
    "bridinajumu_skana", BRIDINAJUMU_SKANA
)

# Datubāzes uzdevumi
#datubazes uzdevumu rinda ar ietilpibu 100 uzd
#lauj db darbibas apstradat atseviska pavediena
dbUzdevumi = queue.Queue(maxsize=100)
pedejaisDBMerijums = 0
#rinda no db sanemto iestatijumu nodosanai galvenajam programmas pavedienam
dbIestatijumi = queue.Queue()
dbIestatijumuVersija = 0



def raditPazinojumu(
    pirmaRinda,
    otraRinda,
    ilgums=3000,
    skana=False
):
    global pazinojumaUzdevums

    #atcel ieprieks ieplanoto pazinojuma aizversanu, lai tas priekslaicigi neaizvertu jauno pazinojumu
    if pazinojumaUzdevums is not None:
        logs.after_cancel(pazinojumaUzdevums)

    #bloke parasto lcd satur atjaunosanu, kamer tiek attelots pazinojums
    indikatori.pazinojumsAktivs = True

    indikatori.raditLCD(
        pirmaRinda,
        otraRinda,
        piespiedu=True
    )

    if aktivs:
        indikatori.raditTM1637(atlikusaisLaiks)

    if skana:
        indikatori.skanasSignals(logs)


    #ieplano pazinojuma aizversanu pec noteikta milisekunzu skaita, noblokejot programmu
    pazinojumaUzdevums = logs.after(
        ilgums,
        aizvertPazinojumu
    )

def pagarinatLaiku():
    global beiguLaiks, atlikusaisLaiks
    global pazinojumaUzdevums

    #nelauj pagarinat laiku, ja sesija nav aktiva vai ir ieslegta manuala vai automatiska pauze
    if not aktivs or automatiskaPauze or manualaPauze:
        return

    if beiguLaiks is None:
        return

    #monotonais laiks nav atkarigs no sistemas pulkstena izmainam
    tagad = time.monotonic()

    #aprekina atlikuso laiku un pieskaita papildu 5 minutes
    #max novers negativu laiku
    #min ierobezo laiku lidz 99 minutem un 59 sekundem
    jaunaisLaiks = min(
        5999,
        max(0, beiguLaiks - tagad) + PAPILDU_LAIKS
    )

    #aprekina jauno sesijas beigu laiku
    beiguLaiks = tagad + jaunaisLaiks

    #noapalo atlikusas sekundes uz augsu
    atlikusaisLaiks = math.ceil(jaunaisLaiks)

    if pazinojumaUzdevums is not None:
        logs.after_cancel(pazinojumaUzdevums)

    indikatori.pazinojumsAktivs = True

    indikatori.raditLCD(
        "+5 MINUTES",
        "Laiks pagarinats",
        piespiedu=True
    )

    indikatori.raditTM1637(atlikusaisLaiks)

    pazinojumaUzdevums = logs.after(
        2000, aizvertPazinojumu
    )

def aizvertPazinojumu():
    global pazinojumaUzdevums

    pazinojumaUzdevums = None
    indikatori.pazinojumsAktivs = False

    if izvelne.aktivaisSkats is None:
        izvelne.raditIzvelni()

    elif izvelne.aktivaisSkats == "Atlikusais laiks":
        izvelne.raditTaimeri(
            atlikusaisLaiks,
            aktivs,
            pauze,
            automatiskaPauze,
            manualaPauze
        )

    elif izvelne.aktivaisSkats in (
        "Vertejums", "Ieteikumi"
    ):
        izvelne.raditVidesDatus(
            pedejaKvalitate,
            pedejieIeteikumi
        )

    elif izvelne.aktivaisSkats in (
        "Macibu ilgums", "Pauzes ilgums"
    ):
        izvelne.raditIestatijumu()

    elif izvelne.aktivaisSkats in izvelne.apakssadalas["Statistika"]:
        izvelne.raditStatistiku()

    else:
        izvelne.raditSensoruDatus(pedejieDati)

def parbauditPogu():
    global ieprieksejaPoga

    nospiesta = vadiba.nolasitPogu()

    #nosaka jaunu pogas nospiesanas bridi, lai, turot pogu, laiks netiktu pagarinats atkartoti
    if nospiesta and not ieprieksejaPoga:
        pagarinatLaiku()

    #saglaba pogas stavokli nakamai parbaudei
    ieprieksejaPoga = nospiesta

    if nospiesta and not ieprieksejaPoga:
        print("Nospiesta +5 min poga")
        pagarinatLaiku()

    #parbauda pogas stavokli ik pec 50ms
    logs.after(50, parbauditPogu)

ieprieksejaEncoderPoga = False

def parbauditTouch():
    global ieprieksejaisTouch

    pieskariens = vadiba.nolasitTouch()

    #reage tikai uz jaunu pieskarienu, nevis nepartrauktu sensoru turesanu
    if pieskariens and not ieprieksejaisTouch:

        #nelauj parslegt sesiju automatiskas pauzes laika
        if not automatiskaPauze:

            #ja sesija nav aktiva vai notiek atputa, sak macibu sesiju
            if not aktivs or pauze:
                saktMacities()
            # ja notiek macibas, sak atputas sesiju    
            else:
                saktPauzi()

    ieprieksejaisTouch = pieskariens

    logs.after(50, parbauditTouch)

def parbauditEncoder():
    global ieprieksejaEncoderPoga
    global macibuIlgums, pauzesIlgums
    global atlikusaisLaiks

    if indikatori.pazinojumsAktivs:
        vadiba.nolasitRotaciju()
        ieprieksejaEncoderPoga = vadiba.nolasitEncoderPogu()

        logs.after(5, parbauditEncoder)
        return

    #nolasa rotadcijas virzienu , 1 - viens virziens, -1 - pretejais, 0-nav kustibas
    virziens = vadiba.nolasitRotaciju()

    #enkodera darbiba ir atkariga no pasreizejas lcd sadalas
    if virziens != 0:

        if izvelne.aktivaisSkats is None:
            izvelne.parvietoties(virziens)

        elif izvelne.aktivaisSkats == "Ieteikumi":
            izvelne.parslēgtIeteikumu(
                virziens,
                pedejaKvalitate,
                pedejieIeteikumi
            )

        elif izvelne.aktivaisSkats in (
            "Macibu ilgums", "Pauzes ilgums"
        ):
            izvelne.mainitIestatijumu(virziens)

    nospiesta = vadiba.nolasitEncoderPogu()

    if nospiesta and not ieprieksejaEncoderPoga:

        if izvelne.aktivaisSkats is not None:

            # Iestatījumu saglabāšana
            if izvelne.aktivaisSkats == "Macibu ilgums":

                #parveido izvelne noraditas minutes sekundes
                macibuIlgums = izvelne.iestatijumaVertiba * 60
                #atjauno ari grafiskas saskarnes iestatijumus
                guiMacibuIlgums.set(str(macibuIlgums // 60))

                if not aktivs and not automatiskaPauze:

                    atlikusaisLaiks = macibuIlgums
                    timerLabel.config(
                        text=f"{atlikusaisLaiks // 60:02d}:"
                            f"{atlikusaisLaiks % 60:02d}"
                    )

                nosutitDBIestatijumus()

            elif izvelne.aktivaisSkats == "Pauzes ilgums":
                pauzesIlgums = izvelne.iestatijumaVertiba * 60
                guiPauzesIlgums.set(str(pauzesIlgums // 60))
                nosutitDBIestatijumus()

            izvelne.aizvertSkatu()

        else:
            izvele = izvelne.apstiprinatIzveli()

            if izvele is not None:

                # Sensoru dati
                if izvelne.aktivaisLimenis == "Sensoru dati":
                    izvelne.atvertSensoruSkatu(
                        izvele, pedejieDati
                    )

                # Vides kvalitāte
                elif izvelne.aktivaisLimenis == "Vides kvalitate":
                    izvelne.atvertVidesSkatu(
                        izvele,
                        pedejaKvalitate,
                        pedejieIeteikumi
                    )

                # Mācību sesija
                elif izvelne.aktivaisLimenis == "Macibu sesija":

                    if izvele == "Sakt macities":
                        saktMacities()

                    elif izvele == "Sakt pauzi":
                        saktPauzi()
                    elif izvele == "Pauzet/Turpinat":
                        pauzetTurpinat()
                    elif izvele == "Apturet sesiju":
                        apturetSesiju()

                    izvelne.atvertTaimeraSkatu()

                    izvelne.raditTaimeri(
                        atlikusaisLaiks,
                        aktivs,
                        pauze,
                        automatiskaPauze,
                        manualaPauze
                    )

                # Iestatījumi
                elif izvelne.aktivaisLimenis == "Iestatijumi":

                    if izvele == "Macibu ilgums":
                        izvelne.atvertIestatijumu(
                            izvele, macibuIlgums
                        )

                    elif izvele == "Pauzes ilgums":
                        izvelne.atvertIestatijumu(
                            izvele, pauzesIlgums
                        )

                elif izvelne.aktivaisLimenis == "Statistika":
                    izvelne.atvertStatistikasSkatu(izvele)
                else:
                    print("Izvelets:", izvele)

    ieprieksejaEncoderPoga = nospiesta

    logs.after(5, parbauditEncoder)

def saktMacities():
    global automatiskaPauze, prombutnesSakums, atlikusaisLaiks, aktivs, pauze, beiguLaiks, manualaPauze

    manualaPauze = False
    ui.pauzesPoga.config(text="Pauzēt")

    automatiskaPauze = False
    prombutnesSakums = None

    apturetTaimeraUzdevumu()

    atlikusaisLaiks = macibuIlgums
    aktivs = True
    pauze = False
    beiguLaiks = time.monotonic() + atlikusaisLaiks

    statusLabel.config(text="Mācību sesija")
    atjaunotTaimeri()


def saktPauzi():
    global automatiskaPauze, prombutnesSakums, atlikusaisLaiks, aktivs, pauze, beiguLaiks, manualaPauze

    manualaPauze = False
    ui.pauzesPoga.config(text="Pauzēt")

    automatiskaPauze = False
    prombutnesSakums = None

    apturetTaimeraUzdevumu()

    atlikusaisLaiks = pauzesIlgums
    aktivs = True
    pauze = True
    beiguLaiks = time.monotonic() + atlikusaisLaiks

    statusLabel.config(text="Atpūtas pauze")
    atjaunotTaimeri()


def apturetTaimeraUzdevumu():
    global taimeraUzdevums

    #atcel ieplanoto taimera funkcijas izsaukumu, lai neveidotos vairaki paraleli taimera cikli
    if taimeraUzdevums is not None:
        logs.after_cancel(taimeraUzdevums)
        taimeraUzdevums = None


def apturetSesiju():
    global automatiskaPauze, prombutnesSakums, manualaPauze

    manualaPauze = False
    ui.pauzesPoga.config(text="Pauzēt")

    automatiskaPauze = False
    prombutnesSakums = None
    global aktivs, atlikusaisLaiks

    apturetTaimeraUzdevumu()

    aktivs = False
    atlikusaisLaiks = macibuIlgums

    statusLabel.config(text="Sesija apturēta")

    timerLabel.config(
        text=f"{macibuIlgums // 60:02d}:00"
    )
def pauzetTurpinat():
    global manualaPauze, manualaisAtlikums
    global automatiskaPauze, aktivs
    global atlikusaisLaiks, beiguLaiks
    global prombutnesSakums

    if manualaPauze:

        manualaPauze = False
        aktivs = True
        prombutnesSakums = None

        #atsak sesiju, aprekinot jaunu beigu laiku no saglabata atlikusa laika
        beiguLaiks = time.monotonic() + manualaisAtlikums

        ui.pauzesPoga.config(text="Pauzēt")

        if pauze:
            statusLabel.config(text="Atpūtas pauze")
        else:
            statusLabel.config(text="Mācību sesija")

        atjaunotTaimeri()

    elif aktivs or automatiskaPauze:

        #ja jau darbojas automatiska pauze, izmanto ieprieks saglabato atlikuso laiku
        if automatiskaPauze:
            manualaisAtlikums = saglabataisLaiks
        else:
            manualaisAtlikums = max(
                0, beiguLaiks - time.monotonic()
            )

        if manualaisAtlikums <= 0:
            return

        manualaPauze = True
        automatiskaPauze = False
        aktivs = True
        prombutnesSakums = None

        apturetTaimeraUzdevumu()

        atlikusaisLaiks = math.ceil(manualaisAtlikums)

        timerLabel.config(
            text=f"{atlikusaisLaiks // 60:02d}:"
                 f"{atlikusaisLaiks % 60:02d}"
        )

        statusLabel.config(text="Manuālā pauze")
        ui.pauzesPoga.config(text="Turpināt")

    else:
        return

    statistika.atjaunotStatistiku(
        aktivs, pauze, automatiskaPauze, manualaPauze
    )

def atjaunotTaimeri():
    global atlikusaisLaiks, aktivs, taimeraUzdevums

    taimeraUzdevums = None

    if not aktivs or manualaPauze:
        return

    #aprekina atlikuso laiku pec faktiska laika starpibas,
    #nevis katra funkcijas izsaukuma atnem vienu sekundi
    #tas samazina taimera nobidi programmas aizkavesanas gadijuma
    atlikusaisLaiks = max(
        0, int(beiguLaiks - time.monotonic() + 0.999)
    )

    minutes = atlikusaisLaiks // 60
    sekundes = atlikusaisLaiks % 60

    timerLabel.config(
        text=f"{minutes:02d}:{sekundes:02d}"
    )

    if atlikusaisLaiks == 0:

        aktivs = False

        if pauze:

            statusLabel.config(text="Pauze pabeigta")

            raditPazinojumu(
                "Pauze beigusies",
                "Laiks macities!",
                skana=taimeraSkana
            )

        else:

            statusLabel.config(text="Laiks atpūtai!")

            statistika.pabeigtSesiju()

            saktPauzi()

            raditPazinojumu(
                "Macibas beidzas",
                "Laiks atpusties",
                skana=taimeraSkana
            )

        return

    taimeraUzdevums = logs.after(
        200, atjaunotTaimeri
    )
def atjaunotGUIStatistiku():

    dati = statistika.iegutStatistiku()

    statMacibuLaiks.config(
        text=statistika.formatetLaiku(
            dati["macibuLaiks"]
        )
    )

    statPauzuLaiks.config(
        text=statistika.formatetLaiku(
            dati["pauzuLaiks"]
        )
    )

    statSesijuSkaits.config(
        text=str(dati["sesijuSkaits"])
    )

def atjaunotLCDTaimeri():
    statistika.atjaunotStatistiku(
        aktivs,
        pauze,
        automatiskaPauze,
        manualaPauze
    )
    izvelne.raditStatistiku()
    atjaunotGUIStatistiku()
    izvelne.raditTaimeri(
        atlikusaisLaiks,
        aktivs,
        pauze,
        automatiskaPauze,
        manualaPauze
    )

    if manualaPauze or automatiskaPauze  or aktivs and (
        izvelne.aktivaisSkats != "Atlikusais laiks"
        or indikatori.pazinojumsAktivs
    ):
        indikatori.raditTM1637(atlikusaisLaiks)

    else:
        indikatori.izslegtTM1637()

    logs.after(1000, atjaunotLCDTaimeri)

def parbauditKlatbutni():
    global atlikusaisLaiks
    global klatbutne
    global prombutnesSakums
    global automatiskaPauze
    global saglabataisLaiks
    global aktivs, beiguLaiks

    klatbutne = kamera.noteiktKlatbutni(kamerasAttels, kamerasStatuss)

    tagad = time.monotonic()

    # Cilvēks ir klāt
    if klatbutne is True:

        prombutnesSakums = None

        kameraLabel.config(
            text="Cilvēks konstatēts",
            fg="#4ade80"
        )

        # Atsāk iepriekš apturēto sesiju
        if automatiskaPauze and not manualaPauze:

            automatiskaPauze = False
            aktivs = True

            beiguLaiks = tagad + saglabataisLaiks

            statusLabel.config(
                text="Mācību sesija atsākta"
            )

            atjaunotTaimeri()

    # Cilvēks nav klāt
    elif klatbutne is False:

        if aktivs and not pauze and not manualaPauze:

            if prombutnesSakums is None:
                prombutnesSakums = tagad

            prombutne = tagad - prombutnesSakums

            kameraLabel.config(
                text=f"Prombūtne: {int(prombutne)} s",
                fg="#facc15"
            )

            # Pēc 15 sekundēm aptur taimeri
            if prombutne >= PROMBUTNES_LIMITS:

                saglabataisLaiks = max(
                    0, math.ceil(beiguLaiks - tagad)
                )
                atlikusaisLaiks = saglabataisLaiks
                aktivs = False
                automatiskaPauze = True

                apturetTaimeraUzdevumu()

                statusLabel.config(
                    text="Automātiskā pauze"
                )

                timerLabel.config(
                    text=f"{saglabataisLaiks // 60:02d}:"
                         f"{saglabataisLaiks % 60:02d}"
                )

        elif automatiskaPauze:

            kameraLabel.config(
                text="Gaida lietotāja atgriešanos",
                fg="#f87171"
            )

        else:

            prombutnesSakums = None

            kameraLabel.config(
                text="Cilvēks nav konstatēts",
                fg="#f87171"
            )

    # Kamera nav pieejama
    else:

        prombutnesSakums = None

        kameraLabel.config(
            text="Kameras kļūda",
            fg="#94a3b8"
        )

    logs.after(1000, parbauditKlatbutni)

# Sensoru datu izlīdzināšana
def apstradatDatus(dati):

    #izveido datu kopiju, lai nemainitu sakotnejos datus
    apstradatieDati = dati.copy()

    for sensors in ("temperatura",
                    "gaisma", "skana"):

        # iegust jaunako un ieprieksejo izlidzinato merijumu
        jaunais = dati.get(sensors)
        ieprieksejais = izlidzinatieDati.get(sensors)

        if jaunais is None:
            apstradatieDati[sensors] = None
            continue

        vertiba = algoritmi.izlidzinasana(
            ieprieksejais,
            jaunais,
            DELTA
        )

        izlidzinatieDati[sensors] = vertiba

        apstradatieDati[sensors] = round(vertiba, 1)

    return apstradatieDati

def atjaunotGrafiku():

    nosaukums = grafikaIzvele.get()

    sensors = grafikuVeidi[nosaukums]

    dati = statistika.iegutGrafikuDatus(sensors)

    grafiki.zimetGrafiku(
        grafikaCanvas,
        dati,
        nosaukums
    )

    if sensors == "kvalitate":
        grafikaLegenda.config(
            text="Pelēks: vides vērtējums | "
                 "Zils: slīdošais vidējais"
        )
    else:
        grafikaLegenda.config(
            text="Pelēks: sākotnējie dati | "
                 "Zils: izlīdzinātie dati"
        )
def atjaunotVidesStatistiku():

    for sensors, nosaukums in statSensoruNosaukumi.items():

        rezultats = statistika.iegutSensoruStatistiku(sensors)
        datuKvalitate = statistika.iegutDatuKvalitati(sensors)
        merijumi = statistika.iegutMerijumuStatistiku(sensors)

        if rezultats is None:

            minimums = "—"
            videja = "—"
            maksimums = "—"

        else:

            minimums = rezultats["min"]
            videja = rezultats["videja"]
            maksimums = rezultats["max"]

        if datuKvalitate is None:

            kvalitatesTeksts = "—"

        else:

            kvalitatesTeksts = f"{datuKvalitate}%"

        statTabula.item(
            sensors,
            values=(
                nosaukums,
                minimums,
                videja,
                maksimums,
                merijumi["aizvietoti"],
                merijumi["nederigi"],
                kvalitatesTeksts
            )
        )

    # Vidējā vides kvalitāte
    videjaKvalitate = statistika.iegutVidejoKvalitati()

    if videjaKvalitate is None:

        statVidejaKvalitate.config(
            text="Vidējā vides kvalitāte: —"
        )

    else:

        statVidejaKvalitate.config(
            text=f"Vidējā vides kvalitāte: {videjaKvalitate}%"
        )

    # Kopējais mērījumu ciklu skaits
    statMerijumuSkaits.config(
        text=f"Mērījumu skaits: {statistika.merijumuSkaits}"
    )

    # Biežākā vides problēma
    if statistika.problemuSkaits:

        #atrod vardnicas atslegu, kurai ir vislielaka vertiba
        problema = max(
            statistika.problemuSkaits,
            key=statistika.problemuSkaits.get
        )

        statBiezakaProblema.config(
            text=f"Biežākā problēma: {problema}"
        )

    else:

        statBiezakaProblema.config(
            text="Biežākā problēma: —"
        )
def parbauditKritiskosApstaklus(dati):
    if not videsBridinajumi:
        kritiskoMerijumuSkaits.clear()
        return
    
    problemas = algoritmi.noteiktKritiskosApstaklus(dati)

    tagad = time.monotonic()

    # Atiestata skaitītājus problēmām,
    # kuras vairs nepastāv
    for problema in kritiskoMerijumuSkaits:

        if problema not in problemas:
            kritiskoMerijumuSkaits[problema] = 0

    # Uzskaita secīgos kritiskos mērījumus
    for problema in problemas:

        #ja problema nav vel vardnica, izmanto 0 un palielina tas merijumu skaitu par 1

        kritiskoMerijumuSkaits[problema] = (
            kritiskoMerijumuSkaits.get(problema, 0) + 1
        )

    # Netraucē jau aktīvu LCD paziņojumu
    if indikatori.pazinojumsAktivs:
        return

    for problema in problemas:

        skaits = kritiskoMerijumuSkaits[problema]

        if skaits < KRITISKIE_MERIJUMI:
            continue

        pedejaisLaiks = pedejieBridinajumi.get(problema)

        if pedejaisLaiks is not None:

            if tagad - pedejaisLaiks < BRIDINAJUMA_INTERVALS:
                continue

        raditPazinojumu(
            "BRIDINAJUMS!",
            problema,
            BRIDINAJUMA_ILGUMS,
            skana=bridinajumuSkana
        )

        pedejieBridinajumi[problema] = tagad

        statistika.registretBridinajumu(problema)
        pievienotDBUzdevumu(
            db.saglabatBridinajumu,
            problema
        )

        break

def atjaunotDatus():
    global pedejaisDBMerijums
    global pedejieDati
    global pedejaKvalitate, pedejieIeteikumi

    #nolasa sakotnejos sensoru merijumus
    sakotnejieDati = sensori.nolasitSensorus(klatbutne)

    #parbauda merijumu derigumu un pieskir statusu
    validetieDati, datuKvalitate = (
        algoritmi.validetSensoruDatus(sakotnejieDati)
    )

    #izlidzina merijumu svarstibas
    dati = apstradatDatus(validetieDati)

    #parskata katra sensora nosaukumu un datu statusu
    #nederigos merijumus neizmanto turpmakajos aprekinos
    for sensors, statuss in datuKvalitate.items():
        if statuss == "nederigs":
            dati[sensors] = None

    parbauditKritiskosApstaklus(dati)

    pedejieDati = dati

    # Vides kvalitātes aprēķināšana
    kvalitate, ieteikumi = algoritmi.analizetVidi(dati)

    pedejaKvalitate = kvalitate
    pedejieIeteikumi = ieteikumi
    # Sensoru datu nosūtīšana uz datubāzi
    tagad = time.monotonic()

    #saglaba merijumus datubaze tikai pec konfiguracija noteikta laika intervala
    if DB_ENABLED and (
        tagad - pedejaisDBMerijums >= DB_INTERVALS
    ):

        #ievieto datubazes darbibu uzdevumu rinda
        #datu kopijas novers to izmainas pirms saglabasanas
        pievienotDBUzdevumu(
            db.saglabatMerijumu,
            dati.copy(),
            kvalitate,
            datuKvalitate.copy()
        )

        pedejaisDBMerijums = tagad

    statistika.uzkratSensoruDatus(
    dati,
    kvalitate,
    ieteikumi,
    datuKvalitate
    )
    
    # LCD atjaunošana
    izvelne.raditSensoruDatus(pedejieDati)

    izvelne.raditVidesDatus(
        pedejaKvalitate,
        pedejieIeteikumi
    )

    temperatura = dati["temperatura"]

    temperaturaLabel.config(
        text=f"{temperatura} °C"
        if temperatura is not None else "Nav datu"
    )
    gaismaLabel.config(
        text=f'{dati["gaisma"]}%' if dati["gaisma"] is not None else "Nav datu"
    )

    skanaLabel.config(
        text=f'{dati["skana"]}%' if dati["skana"] is not None else "Nav datu"
    )

    # Vides kvalitātes attēlošana
    if kvalitate is None:
        kvalitateLabel.config(
            text="Nav datu",
            fg="#94a3b8"
        )
        progress["value"] = 0

    else:
        if kvalitate >= 80:
            krasa = "#4ade80"

        elif kvalitate >= 60:
            krasa = "#facc15"

        else:
            krasa = "#f87171"

        kvalitateLabel.config(
            text=f"{kvalitate}%",
            fg=krasa
        )

        progress["value"] = kvalitate

    # Ieteikumu attēlošana
    if not ieteikumi:
        ieteikumiLabel.config(
            text="Mācību vide ir piemērota!"
        )

    else:
        ieteikumiLabel.config(
            text="\n".join(
                "- " + i for i in ieteikumi
            )
        )

    # Slīdošais vidējais LED vadībai
    videjaKvalitate = algoritmi.slidosaisVidejais(
        kvalitatesVesture,
        kvalitate,
        VIDEJAIS_N
    )

    indikatori.vaditLED(videjaKvalitate)

    statistika.uzkratGrafikuDatus(
    validetieDati,
    dati,
    kvalitate,
    videjaKvalitate
    )

    atjaunotGrafiku()
    atjaunotVidesStatistiku()

    logs.after(5000, atjaunotDatus)
    
def aizvertProgrammu():

    apturetTaimeraUzdevumu()

    kamera.aizvertKameru()

    indikatori.notiritLCD()
    indikatori.izslegtTM1637()
    vadiba.aizvertVadibu()

    if not TEST_MODE:
        GPIO.cleanup()

    logs.destroy()

def saglabatGUIIestatijumus():

    global macibuIlgums
    global pauzesIlgums
    global atlikusaisLaiks
    global taimeraSkana
    global videsBridinajumi
    global bridinajumuSkana

    try:

        macibas = int(guiMacibuIlgums.get())
        pauzes = int(guiPauzesIlgums.get())

        if not (1 <= macibas <= 99):
            raise ValueError

        if not (1 <= pauzes <= 99):
            raise ValueError

        macibuIlgums = macibas * 60
        pauzesIlgums = pauzes * 60
        taimeraSkana = guiTaimeraSkana.get()
        videsBridinajumi = guiVidesBridinajumi.get()
        bridinajumuSkana = guiBridinajumuSkana.get()

        if not aktivs and not automatiskaPauze:

            atlikusaisLaiks = macibuIlgums

            minutes = atlikusaisLaiks // 60
            sekundes = atlikusaisLaiks % 60

            timerLabel.config(
                text=f"{minutes:02d}:{sekundes:02d}"
            )

        iestatijumuStatuss.config(
            text="Iestatījumi saglabāti!",
            fg="#4ade80"
            
        )
        nosutitDBIestatijumus()
    except ValueError:

        iestatijumuStatuss.config(
            text="Ievadi veselu skaitli no 1 līdz 99!",
            fg="#ef4444"
        )

def datubazesDarbinieks():

    db.inicializetDatubazi()

    while True:

        funkcija, argumenti = dbUzdevumi.get()

        try:
            funkcija(*argumenti)

        except Exception as e:
            print("Datubāzes kļūda:", e)

        finally:
            dbUzdevumi.task_done()


def pievienotDBUzdevumu(funkcija, *argumenti):

    if not DB_ENABLED:
        return

    try:
        dbUzdevumi.put_nowait(
            (funkcija, argumenti)
        )

    except queue.Full:
        print("Datubāzes uzdevumu rinda pilna!")


def inicializetDBPavedienu():

    if not DB_ENABLED:
        return

    threading.Thread(
        target=datubazesDarbinieks,
        daemon=True
    ).start()

def saglabatLokalosIestatijumus():

    iestatijumi.saglabatIestatijumus(
        macibuIlgums,
        pauzesIlgums,
        taimeraSkana,
        videsBridinajumi,
        bridinajumuSkana
    )

def nosutitDBIestatijumus():

    global dbIestatijumuVersija

    saglabatLokalosIestatijumus()

    if not DB_ENABLED:
        return
    
    dbIestatijumuVersija += 1

    pievienotDBUzdevumu(
        db.saglabatIestatijumus,
        macibuIlgums,
        pauzesIlgums,
        taimeraSkana,
        videsBridinajumi,
        bridinajumuSkana
    )

def sanemtDBIestatijumus(versija):

    dati = db.nolasitIestatijumus()

    if dati is not None:

        dbIestatijumi.put((versija, dati))

def parbauditDBIestatijumus():

    if not DB_ENABLED:
        return

    pievienotDBUzdevumu(
        sanemtDBIestatijumus,
        dbIestatijumuVersija
    )

    logs.after(
        10000,
        parbauditDBIestatijumus
    )
def pielietotDBIestatijumus():

    global macibuIlgums
    global pauzesIlgums
    global taimeraSkana
    global videsBridinajumi
    global bridinajumuSkana
    global atlikusaisLaiks

    if not DB_ENABLED:
        return

    while not dbIestatijumi.empty():

        versija, dati = dbIestatijumi.get_nowait()

        if versija != dbIestatijumuVersija:
            continue

        try:

            jaunaisMacibuIlgums = int(
                dati["macibu_ilgums"]
            )

            jaunaisPauzesIlgums = int(
                dati["pauzes_ilgums"]
            )

            if not (
                60 <= jaunaisMacibuIlgums <= 5940
                and
                60 <= jaunaisPauzesIlgums <= 5940
            ):
                continue

            jaunieIestatijumi = (
                jaunaisMacibuIlgums,
                jaunaisPauzesIlgums,
                bool(dati["taimera_skana"]),
                bool(dati["vides_bridinajumi"]),
                bool(dati["bridinajumu_skana"])
            )

            pasreizejieIestatijumi = (
                macibuIlgums,
                pauzesIlgums,
                taimeraSkana,
                videsBridinajumi,
                bridinajumuSkana
            )

            if jaunieIestatijumi == pasreizejieIestatijumi:
                continue

            (
                macibuIlgums,
                pauzesIlgums,
                taimeraSkana,
                videsBridinajumi,
                bridinajumuSkana
            ) = jaunieIestatijumi

            guiMacibuIlgums.set(
                str(macibuIlgums // 60)
            )

            guiPauzesIlgums.set(
                str(pauzesIlgums // 60)
            )

            guiTaimeraSkana.set(taimeraSkana)

            guiVidesBridinajumi.set(
                videsBridinajumi
            )

            guiBridinajumuSkana.set(
                bridinajumuSkana
            )

            saglabatLokalosIestatijumus()

            if not aktivs and not automatiskaPauze:

                atlikusaisLaiks = (
                    pauzesIlgums if pauze
                    else macibuIlgums
                )

                minutes = atlikusaisLaiks // 60
                sekundes = atlikusaisLaiks % 60

                timerLabel.config(
                    text=f"{minutes:02d}:{sekundes:02d}"
                )

            print("Saņemti jauni DB iestatījumi!")

        except (ValueError, TypeError, KeyError) as e:

            print("Nederīgi DB iestatījumi:", e)

    logs.after(500, pielietotDBIestatijumus)
# GRAFISKĀ SASKARNE
ui = gui.izveidotGUI(
    macibuIlgums, pauzesIlgums, saktMacities, saktPauzi,
    apturetSesiju, saglabatGUIIestatijumus, atjaunotGrafiku, aizvertProgrammu, pauzetTurpinat
)

logs = ui.logs
kameraLabel = ui.kameraLabel
timerLabel = ui.timerLabel
statusLabel = ui.statusLabel
kvalitateLabel = ui.kvalitateLabel
progress = ui.progress
ieteikumiLabel = ui.ieteikumiLabel
kamerasAttels = ui.kamerasAttels
kamerasStatuss = ui.kamerasStatuss
statVidejaKvalitate = ui.statVidejaKvalitate
statMerijumuSkaits = ui.statMerijumuSkaits
grafikuVeidi = ui.grafikuVeidi
grafikaIzvele = ui.grafikaIzvele
grafikaCanvas = ui.grafikaCanvas
grafikaLegenda = ui.grafikaLegenda
statTabula = ui.statTabula
statSensoruNosaukumi = ui.statSensoruNosaukumi
statBiezakaProblema = ui.statBiezakaProblema
guiMacibuIlgums = ui.guiMacibuIlgums
guiPauzesIlgums = ui.guiPauzesIlgums
guiTaimeraSkana = ui.guiTaimeraSkana
guiVidesBridinajumi = ui.guiVidesBridinajumi
guiBridinajumuSkana = ui.guiBridinajumuSkana

guiTaimeraSkana.set(taimeraSkana)
guiVidesBridinajumi.set(videsBridinajumi)
guiBridinajumuSkana.set(bridinajumuSkana)
iestatijumuStatuss = ui.iestatijumuStatuss
temperaturaLabel = ui.temperaturaLabel
gaismaLabel = ui.gaismaLabel
skanaLabel = ui.skanaLabel
statMacibuLaiks = ui.statMacibuLaiks
statPauzuLaiks = ui.statPauzuLaiks
statSesijuSkaits = ui.statSesijuSkaits

if not TEST_MODE:
    indikatori.inicializetIndikatorus()

# Komponentu inicializācija
kamera.inicializetKameru()
vadiba.inicializetVadibu()
indikatori.inicializetLCD()
indikatori.inicializetTM1637()
inicializetDBPavedienu()
parbauditDBIestatijumus()
pielietotDBIestatijumus()

# LCD izvēlne
izvelne.raditIzvelni()

# Automātiskās funkcijas
atjaunotDatus()
parbauditKlatbutni()
parbauditPogu()
parbauditEncoder()
atjaunotLCDTaimeri()
parbauditTouch()

logs.mainloop()