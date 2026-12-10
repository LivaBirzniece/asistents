import cv2
import math
from pathlib import Path
import tkinter as tk
import math
import time
import tkinter as tk
from tkinter import ttk

from config import *

import sensori
import algoritmi
import indikatori
import kamera

if not TEST_MODE:
    import RPi.GPIO as GPIO


# Klātbūtnes mainīgie
klatbutne = None
prombutnesSakums = None
automatiskaPauze = False
saglabataisLaiks = 0

# Taimera mainīgie
atlikusaisLaiks = MACIBU_LAIKS
aktivs = False
pauze = False

taimeraUzdevums = None
beiguLaiks = None

def saktMacities():
    global automatiskaPauze, prombutnesSakums, atlikusaisLaiks, aktivs, pauze, beiguLaiks

    automatiskaPauze = False
    prombutnesSakums = None

    apturetTaimeraUzdevumu()

    atlikusaisLaiks = MACIBU_LAIKS
    aktivs = True
    pauze = False
    beiguLaiks = time.monotonic() + atlikusaisLaiks

    statusLabel.config(text="Mācību sesija")
    atjaunotTaimeri()


def saktPauzi():
    global automatiskaPauze, prombutnesSakums, atlikusaisLaiks, aktivs, pauze, beiguLaiks

    automatiskaPauze = False
    prombutnesSakums = None

    apturetTaimeraUzdevumu()

    atlikusaisLaiks = PAUZES_LAIKS
    aktivs = True
    pauze = True
    beiguLaiks = time.monotonic() + atlikusaisLaiks

    statusLabel.config(text="Atpūtas pauze")
    atjaunotTaimeri()


def apturetTaimeraUzdevumu():
    global taimeraUzdevums

    if taimeraUzdevums is not None:
        logs.after_cancel(taimeraUzdevums)
        taimeraUzdevums = None


def apturetSesiju():
    global automatiskaPauze, prombutnesSakums

    automatiskaPauze = False
    prombutnesSakums = None
    global aktivs, atlikusaisLaiks

    apturetTaimeraUzdevumu()

    aktivs = False
    atlikusaisLaiks = MACIBU_LAIKS

    statusLabel.config(text="Sesija apturēta")

    timerLabel.config(
        text=f"{MACIBU_LAIKS // 60:02d}:00"
    )


def atjaunotTaimeri():
    global atlikusaisLaiks, aktivs, taimeraUzdevums

    taimeraUzdevums = None

    if not aktivs:
        return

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
        indikatori.skanasSignals(logs)

        if pauze:
            statusLabel.config(text="Pauze pabeigta")
        else:
            statusLabel.config(text="Laiks atpūtai!")
            saktPauzi()

        return

    taimeraUzdevums = logs.after(
        200, atjaunotTaimeri
    )

def parbauditKlatbutni():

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
        if automatiskaPauze:

            automatiskaPauze = False
            aktivs = True

            beiguLaiks = tagad + saglabataisLaiks

            statusLabel.config(
                text="Mācību sesija atsākta"
            )

            atjaunotTaimeri()

    # Cilvēks nav klāt
    elif klatbutne is False:

        if aktivs and not pauze:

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

def atjaunotDatus():

    dati = sensori.nolasitSensorus(klatbutne)

    kvalitate, ieteikumi = algoritmi.analizetVidi(dati)

    temperatura = dati["temperatura"]
    mitrums = dati["mitrums"]

    temperaturaLabel.config(
        text=f"{temperatura} °C"
        if temperatura is not None else "Nav datu"
    )

    mitrumsLabel.config(
        text=f"{mitrums}%"
        if mitrums is not None else "Nav datu"
    )

    gaismaLabel.config(
        text=f'{dati["gaisma"]} / 1023'
    )

    skanaLabel.config(
        text=f'{dati["skana"]} / 1023'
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

    indikatori.vaditLED(kvalitate)

    logs.after(5000, atjaunotDatus)

def aizvertProgrammu():

    apturetTaimeraUzdevumu()

    kamera.aizvertKameru()

    if not TEST_MODE:
        GPIO.cleanup()

    logs.destroy()

# GRAFISKĀ SASKARNE

BG = "#111827"
PANEL = "#1f2937"
TEXT = "#f9fafb"
SECONDARY = "#94a3b8"
ACCENT = "#38bdf8"

logs = tk.Tk()
logs.title("Viedais mācību asistents")
logs.geometry("850x790")
logs.configure(bg=BG)
# Programmas cilnes
notebook = ttk.Notebook(logs)
notebook.pack(fill="both", expand=True)

parskatsTab = tk.Frame(notebook, bg=BG)
kameraTab = tk.Frame(notebook, bg=BG)
statistikaTab = tk.Frame(notebook, bg=BG)
iestatijumiTab = tk.Frame(notebook, bg=BG)

notebook.add(parskatsTab, text="Pārskats")
notebook.add(kameraTab, text="Kamera")
notebook.add(statistikaTab, text="Statistika")
notebook.add(iestatijumiTab, text="Iestatījumi")

logs.protocol(
    "WM_DELETE_WINDOW", aizvertProgrammu
)
if not TEST_MODE:
    indikatori.inicializetIndikatorus()
# TAIMERA PANELIS

timerFrame = tk.Frame(parskatsTab, bg=PANEL)
timerFrame.pack(fill="x", padx=25, pady=10)

statusLabel = tk.Label(
    timerFrame,
    text="Sesija nav aktīva",
    font=("Arial", 12),
    bg=PANEL,
    fg=SECONDARY
)
statusLabel.pack(pady=(10, 0))

timerLabel = tk.Label(
    timerFrame,
    text="25:00",
    font=("Arial", 42, "bold"),
    bg=PANEL,
    fg=TEXT
)
timerLabel.pack()

buttonFrame = tk.Frame(timerFrame, bg=PANEL)
buttonFrame.pack(pady=10)

tk.Button(
    buttonFrame,
    text="Sākt mācīties",
    command=saktMacities,
    bg="#16a34a",
    fg="white",
    width=15
).pack(side="left", padx=5)

tk.Button(
    buttonFrame,
    text="Sākt pauzi",
    command=saktPauzi,
    bg="#2563eb",
    fg="white",
    width=15
).pack(side="left", padx=5)

tk.Button(
    buttonFrame,
    text="Apturēt",
    command=apturetSesiju,
    bg="#dc2626",
    fg="white",
    width=15
).pack(side="left", padx=5)

# SENSORU PANELIS

sensorFrame = tk.Frame(parskatsTab, bg=BG)
sensorFrame.pack(fill="x", padx=25, pady=10)

sensorFrame.columnconfigure(0, weight=1)
sensorFrame.columnconfigure(1, weight=1)


def izveidotSensoruPaneli(nosaukums, rinda, kolonna):

    panelis = tk.Frame(sensorFrame, bg=PANEL)

    panelis.grid(
        row=rinda,
        column=kolonna,
        padx=5,
        pady=5,
        sticky="nsew"
    )

    tk.Label(
        panelis,
        text=nosaukums,
        font=("Arial", 11),
        bg=PANEL,
        fg=SECONDARY
    ).pack(pady=(10, 0))

    vertiba = tk.Label(
        panelis,
        text="--",
        font=("Arial", 22, "bold"),
        bg=PANEL,
        fg=TEXT
    )

    vertiba.pack(pady=(5, 12))

    return vertiba


temperaturaLabel = izveidotSensoruPaneli(
    "Temperatūra", 0, 0
)

mitrumsLabel = izveidotSensoruPaneli(
    "Gaisa mitrums", 0, 1
)

gaismaLabel = izveidotSensoruPaneli(
    "Apgaismojums (ADC)", 1, 0
)

skanaLabel = izveidotSensoruPaneli(
    "Troksnis (ADC)", 1, 1
)

# KVALITĀTES PANELIS

qualityFrame = tk.Frame(parskatsTab, bg=PANEL)
qualityFrame.pack(fill="x", padx=25, pady=5)

tk.Label(
    qualityFrame,
    text="Mācību vides kvalitāte",
    font=("Arial", 14),
    bg=PANEL,
    fg=TEXT
).pack(pady=(10, 0))

kvalitateLabel = tk.Label(
    qualityFrame,
    text="--%",
    font=("Arial", 30, "bold"),
    bg=PANEL,
    fg=ACCENT
)
kvalitateLabel.pack(pady=5)

progress = ttk.Progressbar(
    qualityFrame,
    orient="horizontal",
    mode="determinate",
    maximum=100,
    length=500
)

progress.pack(pady=5)

ieteikumiLabel = tk.Label(
    qualityFrame,
    text="",
    font=("Arial", 11),
    bg=PANEL,
    fg=TEXT,
    justify="left"
)

ieteikumiLabel.pack(pady=10)

# KAMERAS STATUSS


kameraLabel = tk.Label(
    logs,
    text="Kamera nav pieejama",
    font=("Arial", 11),
    bg=BG,
    fg=SECONDARY
)

kameraLabel.pack(pady=8)

# KAMERAS CILNE

tk.Label(
    kameraTab,
    text="Cilvēka klātbūtnes noteikšana",
    font=("Arial", 20, "bold"),
    bg=BG,
    fg=TEXT
).pack(pady=20)

kamerasAttels = tk.Label(
    kameraTab,
    bg="black",
    text="Gaida kameras attēlu...",
    fg=TEXT
)

kamerasAttels.pack(pady=10)

kamerasStatuss = tk.Label(
    kameraTab,
    text="Kamera tiek inicializēta",
    font=("Arial", 14),
    bg=BG,
    fg=TEXT
)

kamerasStatuss.pack(pady=10)

tk.Label(
    kameraTab,
    text="Noteikšanas algoritms: MobileNet-SSD",
    bg=BG,
    fg=SECONDARY
).pack(pady=5)
#---------------
kamera.inicializetKameru()

atjaunotDatus()

parbauditKlatbutni()

logs.mainloop()