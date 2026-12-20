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
# None nozīmē, ka klātbūtne nav zināma, bet False norāda uz prombūtni.
klatbutne = None
prombutnesSakums = None
automatiskaPauze = False
manualaPauze = False
manualaisAtlikums = 0.0
saglabataisLaiks = 0

ieprieksejaisTouch = False

# Taimera mainīgie
# Ja failā trūkst iestatījuma, izmanto noklusējuma vērtību no config.py.
macibuIlgums = lokalieIestatijumi.get(
    "macibu_ilgums", MACIBU_LAIKS
)
pauzesIlgums = lokalieIestatijumi.get(
    "pauzes_ilgums", PAUZES_LAIKS
)

atlikusaisLaiks = macibuIlgums
aktivs = False
# Šis mainīgais atšķir atpūtas sesiju no mācībām. Taimera apturēšanu uzskaita atsevišķi.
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
# Rindā var ievietot līdz 100 datubāzes uzdevumiem.
# Tos apstrādā atsevišķā pavedienā.
dbUzdevumi = queue.Queue(maxsize=100)
pedejaisDBMerijums = 0
# Ar šo rindu galvenajam pavedienam nodod no datubāzes saņemtos iestatījumus.
dbIestatijumi = queue.Queue()
dbIestatijumuVersija = 0



def raditPazinojumu(
    pirmaRinda,
    otraRinda,
    ilgums=3000,
    skana=False
):
    global pazinojumaUzdevums

    # Atceļ iepriekš ieplānoto aizvēršanu, lai jaunais paziņojums nepazustu priekšlaicīgi.
    if pazinojumaUzdevums is not None:
        logs.after_cancel(pazinojumaUzdevums)

    # Kamēr redzams paziņojums, aptur parastā LCD satura atjaunošanu.
    indikatori.pazinojumsAktivs = True

    # Ar piespiedu=True paziņojumu var parādīt arī tad, kad LCD atjaunošana ir bloķēta.
    indikatori.raditLCD(
        pirmaRinda,
        otraRinda,
        piespiedu=True
    )

    if aktivs:
        indikatori.raditTM1637(atlikusaisLaiks)

    if skana:
        indikatori.skanasSignals(logs)


    # Ieplāno paziņojuma aizvēršanu pēc norādītā milisekunžu skaita, nebloķējot programmu.
    pazinojumaUzdevums = logs.after(
        ilgums,
        aizvertPazinojumu
    )

def pagarinatLaiku():
    global beiguLaiks, atlikusaisLaiks
    global pazinojumaUzdevums

    # Laiku var pagarināt tikai aktīvai sesijai, kas nav apturēta.
    if not aktivs or automatiskaPauze or manualaPauze:
        return

    if beiguLaiks is None:
        return

    # Sistēmas pulksteņa izmaiņas neietekmē monotono laika skaitītāju.
    tagad = time.monotonic()

    # Atlikušajam laikam pieskaita piecas minūtes.
    # Funkcija max nepieļauj negatīvu atlikušo laiku.
    # Funkcija min ierobežo ilgumu līdz 99 minūtēm un 59 sekundēm.
    jaunaisLaiks = min(
        5999,
        max(0, beiguLaiks - tagad) + PAPILDU_LAIKS
    )

    # Aprēķina jauno sesijas beigu laiku.
    beiguLaiks = tagad + jaunaisLaiks

    # Atlikušo sekunžu skaitu noapaļo uz augšu.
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

    # Pēc paziņojuma aizvēršanas atjauno izvēlni vai tajā atvērto skatu.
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

    # Reaģē tikai uz nospiešanas brīdi, lai pogas turēšana atkārtoti nepagarinātu sesiju.
    if nospiesta and not ieprieksejaPoga:
        pagarinatLaiku()

    # Saglabā pogas stāvokli nākamajai pārbaudei.
    ieprieksejaPoga = nospiesta

    # Pogas stāvokli pārbauda ik pēc 50 ms.
    logs.after(50, parbauditPogu)

ieprieksejaEncoderPoga = False

def parbauditTouch():
    global ieprieksejaisTouch

    pieskariens = vadiba.nolasitTouch()

    # Uz katru pieskārienu reaģē tikai vienreiz.
    if pieskariens and not ieprieksejaisTouch:

        # Automātiskās pauzes laikā sesiju pārslēgt nevar.
        if not automatiskaPauze:

            # Ja sesija nav aktīva vai notiek atpūta, sāk mācību sesiju.
            if not aktivs or pauze:
                saktMacities()
            # Ja notiek mācības, sāk atpūtas sesiju.
            else:
                saktPauzi()

    ieprieksejaisTouch = pieskariens

    logs.after(50, parbauditTouch)

def parbauditEncoder():
    global ieprieksejaEncoderPoga
    global macibuIlgums, pauzesIlgums
    global atlikusaisLaiks

    # Paziņojuma laikā enkoderu nolasa, bet izvēlnes darbības neveic.
    if indikatori.pazinojumsAktivs:
        vadiba.nolasitRotaciju()
        ieprieksejaEncoderPoga = vadiba.nolasitEncoderPogu()

        logs.after(5, parbauditEncoder)
        return

    # Vērtības 1 un −1 apzīmē pretējus pagrieziena virzienus, bet 0 nozīmē, ka kustības nav.
    virziens = vadiba.nolasitRotaciju()

    # Enkodera darbība ir atkarīga no pašreizējās LCD izvēlnes sadaļas.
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

        # Atvērtā skatā pogas nospiešana apstiprina izmaiņas vai aizver skatu.
        if izvelne.aktivaisSkats is not None:

            # Iestatījumu saglabāšana
            if izvelne.aktivaisSkats == "Macibu ilgums":

                # Izvēlnē norādītās minūtes pārvērš sekundēs.
                macibuIlgums = izvelne.iestatijumaVertiba * 60
                # Atjaunina arī grafiskās saskarnes iestatījumus.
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
            # Izvēlnē tā pati poga atver sadaļu vai izvēlas darbību.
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

    # Pirms jaunas sesijas atceļ iepriekšējā taimera nākamo izsaukumu.
    apturetTaimeraUzdevumu()

    atlikusaisLaiks = macibuIlgums
    aktivs = True
    pauze = False
    # No beigu laika katrā atjaunināšanas reizē aprēķina atlikušo laiku.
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

    # Atceļ ieplānoto izsaukumu, lai vienlaikus nedarbotos vairāki taimera cikli.
    if taimeraUzdevums is not None:
        logs.after_cancel(taimeraUzdevums)
        taimeraUzdevums = None


def apturetSesiju():
    global automatiskaPauze, prombutnesSakums, manualaPauze

    manualaPauze = False
    ui.pauzesPoga.config(text="Pauzēt")

    automatiskaPauze = False
    prombutnesSakums = None
    global aktivs, atlikusaisLaiks, pauze
    pauze = False

    apturetTaimeraUzdevumu()

    aktivs = False
    # Pēc sesijas apturēšanas taimerī atkal rāda pilnu mācību ilgumu.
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

    # Viena poga gan aptur, gan atsāk laika atskaiti.
    if manualaPauze:

        manualaPauze = False
        aktivs = True
        prombutnesSakums = None

        # Atsāk sesiju un no saglabātā atlikušā laika aprēķina jauno beigu laiku.
        beiguLaiks = time.monotonic() + manualaisAtlikums

        ui.pauzesPoga.config(text="Pauzēt")

        if pauze:
            statusLabel.config(text="Atpūtas pauze")
        else:
            statusLabel.config(text="Mācību sesija")

        atjaunotTaimeri()

    elif aktivs or automatiskaPauze:

        # Ja automātiskā pauze jau ir aktīva, izmanto iepriekš saglabāto atlikušo laiku.
        if automatiskaPauze:
            manualaisAtlikums = saglabataisLaiks
        else:
            # Saglabā arī sekundes daļu, lai atkārtotas pauzes nepagarinātu sesiju.
            manualaisAtlikums = max(
                0, beiguLaiks - time.monotonic()
            )

        if manualaisAtlikums <= 0:
            return

        # Manuālās pauzes laikā kamera nevar automātiski atsākt sesiju.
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
    global atlikusaisLaiks, aktivs, taimeraUzdevums, pauze

    taimeraUzdevums = None

    if not aktivs or manualaPauze:
        return

    # Atlikušo laiku aprēķina kā starpību starp sesijas beigu laiku
    # un pašreizējo laiku. Tā samazina taimera nobīdi,
    # ja funkcijas izsaukums aizkavējas.
    atlikusaisLaiks = max(
        0, math.ceil(beiguLaiks - time.monotonic())
    )

    minutes = atlikusaisLaiks // 60
    sekundes = atlikusaisLaiks % 60

    timerLabel.config(
        text=f"{minutes:02d}:{sekundes:02d}"
    )

    if atlikusaisLaiks == 0:

        aktivs = False

        # Pēc atpūtas gaida lietotāja darbību, bet pēc mācībām atpūtu sāk automātiski.
        if pauze:
            pauze = False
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

    # Saglabā izsaukuma identifikatoru, lai pauzes laikā varētu atcelt atjaunināšanu.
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

    # Pauzēs laiku vienmēr rāda uz TM1637. Aktīvā sesijā to rāda, ja LCD aizņem cits saturs.
    if manualaPauze or automatiskaPauze  or aktivs and (
        izvelne.aktivaisSkats != "Atlikusais laiks"
        or indikatori.pazinojumsAktivs
    ):
        indikatori.raditTM1637(atlikusaisLaiks)

    else:
        indikatori.izslegtTM1637()

    # Reizi sekundē atjauno gan laika uzskaiti, gan displejos redzamos datus.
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
        # Lietotāja atgriešanās atceļ tikai automātisko pauzi.
        if automatiskaPauze and not manualaPauze:

            automatiskaPauze = False
            aktivs = True

            # Pieskaita tikai atlikušo laiku, lai prombūtne nesaīsinātu sesiju.
            beiguLaiks = tagad + saglabataisLaiks

            statusLabel.config(
                text="Mācību sesija atsākta"
            )

            atjaunotTaimeri()

    # Cilvēks nav klāt
    # Prombūtnes ilgumu uzskaita tikai mācību laikā.
    elif klatbutne is False:

        if aktivs and not pauze and not manualaPauze:

            # Prombūtni skaita no pirmās pārbaudes, kurā cilvēks nav konstatēts.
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

    # Izveido datu kopiju, lai saglabātu sākotnējos datus nemainītus.
    apstradatieDati = dati.copy()

    for sensors in ("temperatura",
                    "gaisma", "skana"):

        # Iegūst jaunāko mērījumu un iepriekšējo izlīdzināto vērtību.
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

        # Nākamajam aprēķinam saglabā vērtību pirms noapaļošanas.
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

    # Kvalitātes grafikā zilā līnija rāda slīdošo vidējo, tāpēc maina leģendu.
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

        # Atrod vārdnīcas atslēgu, kurai atbilst lielākā vērtība.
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

    # Ja problēma vairs nepastāv,
    # atiestata tās skaitītāju.
    for problema in kritiskoMerijumuSkaits:

        if problema not in problemas:
            kritiskoMerijumuSkaits[problema] = 0

    # Uzskaita secīgos kritiskos mērījumus
    for problema in problemas:

        # Ja problēma konstatēta pirmoreiz, skaitīšanu sāk no nulles un pieskaita 1.

        kritiskoMerijumuSkaits[problema] = (
            kritiskoMerijumuSkaits.get(problema, 0) + 1
        )

    # Netraucē jau aktīvu LCD paziņojumu
    if indikatori.pazinojumsAktivs:
        return

    for problema in problemas:

        skaits = kritiskoMerijumuSkaits[problema]

        # Brīdina tikai pēc vairākiem secīgiem kritiskiem mērījumiem.
        if skaits < KRITISKIE_MERIJUMI:
            continue

        pedejaisLaiks = pedejieBridinajumi.get(problema)

        # Katrai problēmai atkārtota brīdinājuma intervālu skaita atsevišķi.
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
        if not TEST_MODE:
            pievienotDBUzdevumu(
                db.saglabatBridinajumu,
                problema
            )

        break

def atjaunotDatus():
    global pedejaisDBMerijums
    global pedejieDati
    global pedejaKvalitate, pedejieIeteikumi

    # Nolasa sākotnējos sensoru mērījumus.
    sakotnejieDati = sensori.nolasitSensorus(klatbutne)

    # Pārbauda mērījumu derīgumu un piešķir tiem statusu.
    validetieDati, datuKvalitate = (
        algoritmi.validetSensoruDatus(sakotnejieDati)
    )

    # Izlīdzina mērījumu svārstības.
    dati = apstradatDatus(validetieDati)

    # Pārbauda katra sensora datu statusu.
    # Nederīgos mērījumus turpmākajos aprēķinos neizmanto.
    for sensors, statuss in datuKvalitate.items():
        if statuss == "nederigs":
            dati[sensors] = None

    # Aizvietots mērījums pārtrauc attiecīgā sensora kritisko mērījumu virkni.
    parbauditKritiskosApstaklus({
        sensors: dati[sensors]
        for sensors, statuss in datuKvalitate.items()
        if statuss == "derigs"
    })

    pedejieDati = dati

    # Vides kvalitātes aprēķināšana
    kvalitate, ieteikumi = algoritmi.analizetVidi(dati)

    pedejaKvalitate = kvalitate
    pedejieIeteikumi = ieteikumi
    # Sensoru datu nosūtīšana uz datubāzi
    tagad = time.monotonic()

    # Mērījumus saglabā tikai pēc iestatītā laika intervāla beigām.
    if DB_ENABLED and not TEST_MODE and (
        tagad - pedejaisDBMerijums >= DB_INTERVALS
    ):

        # Saglabāšanas uzdevumu ievieto datubāzes uzdevumu rindā.
        # Datu kopijas saglabā vērtības tādas, kādas tās bija uzdevuma izveides brīdī.
        pievienotDBUzdevumu(
            db.saglabatMerijumu,
            dati.copy(),
            kvalitate,
            datuKvalitate.copy()
        )

        pedejaisDBMerijums = tagad

    # Statistikā iekļauj katru mērījumu ciklu neatkarīgi no saglabāšanas biežuma datubāzē.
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

    # Pirms loga aizvēršanas aptur taimeri un atbrīvo ierīces.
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

        # Abiem ilgumiem piemēro tās pašas robežas, kas LCD izvēlnē.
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

        nosutitDBIestatijumus()
    except ValueError:

        iestatijumuStatuss.config(
            text="Ievadi veselu skaitli no 1 līdz 99!",
            fg="#ef4444"
        )

def datubazesDarbinieks():

    db.inicializetDatubazi()

    while True:

        # Ja rinda ir tukša, nākamo uzdevumu gaida tikai datubāzes pavediens.
        funkcija, argumenti = dbUzdevumi.get()

        try:
            # Zvaigznīte izvērš rindā saglabātos argumentus atsevišķos funkcijas argumentos.
            funkcija(*argumenti)

        except Exception as e:
            print("Datubāzes kļūda:", e)

        finally:
            # Arī kļūdas gadījumā atzīmē, ka uzdevuma apstrāde ir beigusies.
            dbUzdevumi.task_done()


def pievienotDBUzdevumu(funkcija, *argumenti):

    if not DB_ENABLED:
        return

    try:
        # Ja rinda ir pilna, uzdevumu izlaiž, lai saskarnei nebūtu jāgaida.
        dbUzdevumi.put_nowait(
            (funkcija, argumenti)
        )
        return True
    except queue.Full:
        print("Datubāzes uzdevumu rinda pilna!")
        return False

def inicializetDBPavedienu():

    if not DB_ENABLED:
        return

    threading.Thread(
        target=datubazesDarbinieks,
        daemon=True
    ).start()

def saglabatLokalosIestatijumus():

    return iestatijumi.saglabatIestatijumus(
        macibuIlgums,
        pauzesIlgums,
        taimeraSkana,
        videsBridinajumi,
        bridinajumuSkana
    )

def nosutitDBIestatijumus():

    global dbIestatijumuVersija

    # Iestatījumus saglabā lokāli arī tad, ja datubāze ir atspējota.
    if not saglabatLokalosIestatijumus():
        iestatijumuStatuss.config(text="Neizdevās saglabāt failā!", fg="#ef4444")
        return

    dbIestatijumuVersija += 1
    if not DB_ENABLED:
        iestatijumuStatuss.config(text="Saglabāts lokāli.", fg="#4ade80")
        return

    pievienots = pievienotDBUzdevumu(
        saglabatDBVersiju,
        dbIestatijumuVersija,
        macibuIlgums,
        pauzesIlgums,
        taimeraSkana,
        videsBridinajumi,
        bridinajumuSkana
    )
    iestatijumuStatuss.config(
        text="Saglabāts lokāli. Nosūta…" if pievienots else "Saglabāts tikai lokāli. Rinda pilna!",
        fg="#94a3b8" if pievienots else "#ef4444"
    )


def saglabatDBVersiju(versija, *argumenti):
    # Saglabāšanas rezultātu saskarne saņem tajā pašā rindā kā iestatījumus.
    izdevas = db.saglabatIestatijumus(*argumenti)
    dbIestatijumi.put((versija, izdevas))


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

    # Rindu nolasa galvenajā pavedienā, jo tas pārvalda saskarnes elementus.
    while not dbIestatijumi.empty():

        versija, dati = dbIestatijumi.get_nowait()

        # Izlaiž atbildi, ja pēc pieprasījuma vietējie iestatījumi ir mainīti.
        if versija != dbIestatijumuVersija:
            continue

        if isinstance(dati, bool):
            iestatijumuStatuss.config(
                text="Iestatījumi saglabāti!" if dati else "Saglabāts tikai lokāli. Datubāzes kļūda!",
                fg="#4ade80" if dati else "#ef4444"
            )
            continue

        try:

            jaunaisMacibuIlgums = int(
                dati["macibu_ilgums"]
            )

            jaunaisPauzesIlgums = int(
                dati["pauzes_ilgums"]
            )

            # Datubāzē ilgumu glabā sekundēs, bet izvēlnē pieļauj 1–99 minūtes.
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

            # Ja nekas nav mainījies, izlaiž saskarnes atjaunošanu un faila pārrakstīšanu.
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

            if not saglabatLokalosIestatijumus():
                iestatijumuStatuss.config(text="Neizdevās saglabāt failā!", fg="#ef4444")

            if not aktivs and not automatiskaPauze:

                atlikusaisLaiks = macibuIlgums

                minutes = atlikusaisLaiks // 60
                sekundes = atlikusaisLaiks % 60

                timerLabel.config(
                    text=f"{minutes:02d}:{sekundes:02d}"
                )

            print("Saņemti jauni DB iestatījumi!")

        except (ValueError, TypeError, KeyError) as e:

            print("Nederīgi DB iestatījumi:", e)

    logs.after(500, pielietotDBIestatijumus)
# Grafiskā saskarne
# Saskarnei nodod funkcijas, kuras izsauks, kad lietotājs veiks attiecīgo darbību.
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
# Atsevišķi ieplāno iestatījumu pieprasīšanu un saņemto datu apstrādi.
parbauditDBIestatijumus()
pielietotDBIestatijumus()

# LCD izvēlne
izvelne.raditIzvelni()

# Automātiskās funkcijas
# Katru pārbaudi sāk vienreiz. Nākamo izsaukumu tā ieplāno ar logs.after.
atjaunotDatus()
parbauditKlatbutni()
parbauditPogu()
parbauditEncoder()
atjaunotLCDTaimeri()
parbauditTouch()

# Tkinter apstrādā lietotāja darbības un izpilda ieplānotos izsaukumus.
logs.mainloop()