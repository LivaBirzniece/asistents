import cv2
import math
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import time
import random
from PIL import Image, ImageTk

TEST_MODE = True

# Kameras iestatījumi
CAMERA_INDEX = 0
CONFIDENCE = 0.5
PROMBUTNES_LIMITS = 15
SHOW_CAMERA = True

BASE_DIR = Path(__file__).resolve().parent

kamera = None
net = None
klatbutne = None

prombutnesSakums = None
automatiskaPauze = False
saglabataisLaiks = 0

if not TEST_MODE:
    import RPi.GPIO as GPIO
    import spidev


# Analogie sensori - MCP3008 kanāli
GAISMA = 0
SKANA = 1
TEMPERATURA = 2

# Digitālie sensori - BOARD numerācija
DHT11 = 7
BUTTON = 16

ENCODER_CLK = 11
ENCODER_DT = 13
ENCODER_SW = 15

# Indikatori
BUZZER = 12
LED_RED = 18
LED_GREEN = 22

# Mācību sesijas iestatījumi
MACIBU_LAIKS = 25 * 60
PAUZES_LAIKS = 5 * 60

atlikusaisLaiks = MACIBU_LAIKS
aktivs = False
pauze = False

def inicializetGPIO():
    GPIO.setmode(GPIO.BOARD)

    # Digitālās ieejas
    GPIO.setup(BUTTON, GPIO.IN,
               pull_up_down=GPIO.PUD_UP)

    GPIO.setup(ENCODER_CLK, GPIO.IN,
               pull_up_down=GPIO.PUD_UP)

    GPIO.setup(ENCODER_DT, GPIO.IN,
               pull_up_down=GPIO.PUD_UP)

    GPIO.setup(ENCODER_SW, GPIO.IN,
               pull_up_down=GPIO.PUD_UP)

    # Digitālās izejas
    GPIO.setup(BUZZER, GPIO.OUT, initial=GPIO.LOW)
    GPIO.setup(LED_RED, GPIO.OUT, initial=GPIO.LOW)
    GPIO.setup(LED_GREEN, GPIO.OUT, initial=GPIO.LOW)

def inicializetKameru():
    global kamera, net

    net = cv2.dnn.readNetFromCaffe(
        str(BASE_DIR / "deploy.prototxt"),
        str(BASE_DIR / "mobilenet_iter_73000.caffemodel")
    )

    kamera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if kamera.isOpened():
        print("Kamera veiksmigi atverta")
    else:
        print("Neizdevas atvert kameru")
# ==========================================
# MCP3008 ADC
# ==========================================

def read_analog_signal(channel):
    spi = spidev.SpiDev()
    spi.open(0, 0)
    spi.max_speed_hz = 1000000

    try:
        cmd = [1, (8 + channel) << 4, 0]
        response = spi.xfer2(cmd)

        adc_out = ((response[1] & 3) << 8) + response[2]

        return adc_out

    finally:
        spi.close()

# Analogais gaismas sensors
def nolasitGaismu():
    if TEST_MODE:
        return random.randint(200, 900)
    
    return read_analog_signal(GAISMA)


# Analogais skaņas sensors
def nolasitSkanu():
    if TEST_MODE:
        return random.randint(100, 800)

    return read_analog_signal(SKANA)


# Analogais temperatūras sensors
def nolasitTemperaturu():
    if TEST_MODE:
        return round(random.uniform(18, 28), 1)

    adc = read_analog_signal(TEMPERATURA)

    # Vēl jāpievieno temperatūras
    # pārveidošanas formula

    return None


# Digitālais mitruma sensors - DHT11
def nolasitMitrumu():
    if TEST_MODE:
        return random.randint(30, 70)

    # Vēl jāpievieno DHT11 bibliotēka
    # un sensora nolasīšanas kods

    return None


# Kamera - cilvēka klātbūtnes noteikšana
def noteiktKlatbutni():

    if kamera is None or not kamera.isOpened():
        print("Kamera nav atverta")
        return None

    ret, attels = kamera.read()

    if not ret:
        print("Neizdevas nolasit attelu")
        return None

    augstums, platums = attels.shape[:2]

    blob = cv2.dnn.blobFromImage(
        attels,
        0.007843,
        (300, 300),
        (127.5, 127.5, 127.5)
    )

    net.setInput(blob)
    detections = net.forward()

    cilveks = False

    for i in range(detections.shape[2]):

        confidence = detections[0, 0, i, 2]
        klase = int(detections[0, 0, i, 1])

        if klase == 15 and confidence >= CONFIDENCE:

            cilveks = True

            x1 = int(detections[0, 0, i, 3] * platums)
            y1 = int(detections[0, 0, i, 4] * augstums)
            x2 = int(detections[0, 0, i, 5] * platums)
            y2 = int(detections[0, 0, i, 6] * augstums)

            cv2.rectangle(
                attels,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            cv2.putText(
                attels,
                f"Person: {confidence * 100:.1f}%",
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    # Kameras attēla attēlošana GUI
    rgbAttels = cv2.cvtColor(
        attels, cv2.COLOR_BGR2RGB
    )

    bilde = Image.fromarray(rgbAttels)
    bilde = bilde.resize((640, 480))

    foto = ImageTk.PhotoImage(bilde)

    kamerasAttels.config(image=foto, text="")
    kamerasAttels.image = foto

    # Kameras statuss
    if cilveks:
        kamerasStatuss.config(
            text="Cilvēks konstatēts",
            fg="#4ade80"
        )
    else:
        kamerasStatuss.config(
            text="Cilvēks nav konstatēts",
            fg="#f87171"
        )

    print("Kameras rezultats:", cilveks)

    return cilveks
# Visu sensoru datu nolasīšana
def nolasitSensorus():
    return {
        "temperatura": nolasitTemperaturu(),
        "mitrums": nolasitMitrumu(),
        "gaisma": nolasitGaismu(),
        "skana": nolasitSkanu(),
        "klatbutne": klatbutne
    }


def analizetVidi(dati):

    kvalitate = 100
    ieteikumi = []

    temperatura = dati["temperatura"]
    mitrums = dati["mitrums"]
    gaisma = dati["gaisma"]
    skana = dati["skana"]

    if None in (temperatura, mitrums, gaisma, skana):
        return None, ["Nav pieejami visi sensoru dati"]

    # Temperatūras pārbaude
    if temperatura < 20:
        kvalitate -= 25
        ieteikumi.append("Telpā ir pārāk auksts")

    elif temperatura > 24:
        kvalitate -= 25
        ieteikumi.append("Telpā ir pārāk silts")

    # Gaisa mitruma pārbaude
    if mitrums < 40:
        kvalitate -= 25
        ieteikumi.append("Gaiss ir pārāk sauss")

    elif mitrums > 60:
        kvalitate -= 25
        ieteikumi.append("Pārāk augsts gaisa mitrums")

    # Apgaismojuma pārbaude
    if gaisma < 400:
        kvalitate -= 25
        ieteikumi.append("Uzlabot apgaismojumu")

    # Trokšņa pārbaude
    if skana > 600:
        kvalitate -= 25
        ieteikumi.append("Samazināt apkārtējo troksni")

    return kvalitate, ieteikumi

def vaditLED(kvalitate):

    if TEST_MODE:
        return

    if kvalitate is None:
        GPIO.output(LED_RED, False)
        GPIO.output(LED_GREEN, False)

    elif kvalitate >= 80:
        GPIO.output(LED_GREEN, True)
        GPIO.output(LED_RED, False)

    elif kvalitate >= 60:
        GPIO.output(LED_GREEN, True)
        GPIO.output(LED_RED, True)

    else:
        GPIO.output(LED_GREEN, False)
        GPIO.output(LED_RED, True)

def skanasSignals():

    if TEST_MODE:
        logs.bell()
        return

    pwm = GPIO.PWM(BUZZER, 1000)
    pwm.start(50)

    logs.after(500, pwm.stop)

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
        skanasSignals()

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

    klatbutne = noteiktKlatbutni()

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

    dati = nolasitSensorus()

    kvalitate, ieteikumi = analizetVidi(dati)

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

    vaditLED(kvalitate)

    logs.after(5000, atjaunotDatus)

def aizvertProgrammu():

    apturetTaimeraUzdevumu()

    if kamera is not None:
        kamera.release()

    cv2.destroyAllWindows()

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
    inicializetGPIO()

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
inicializetKameru()

atjaunotDatus()

parbauditKlatbutni()

logs.mainloop()