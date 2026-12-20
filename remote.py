import queue
import threading
import tkinter as tk
from tkinter import ttk
import db
import grafiki

from config import DB_ENABLED


def formatetVertibu(vertiba, vieniba=""):

    if vertiba is None:
        return "Nav datu"

    return f"{vertiba:.1f} {vieniba}".strip()


uzdevumi = queue.Queue()
atbildes = queue.Queue()
gaida = set()


def pieprasit(funkcija, apstradat, *argumenti):
    # Kamēr gaida atbildi, atkārtotus periodiskos pieprasījumus neuzkrāj.
    if DB_ENABLED and funkcija not in gaida:
        gaida.add(funkcija)
        uzdevumi.put((funkcija, apstradat, argumenti))


def dbDarbinieks():
    while True:
        funkcija, apstradat, argumenti = uzdevumi.get()
        try:
            dati = funkcija(*argumenti)
        except Exception as kluda:
            print("Datubāzes kļūda:", kluda)
            dati = None
        atbildes.put((funkcija, apstradat, dati))
        uzdevumi.task_done()


def apstradatAtbildes():
    # Tikai galvenais pavediens drīkst mainīt Tkinter elementus.
    logs.after(100, apstradatAtbildes)
    while True:
        try:
            funkcija, apstradat, dati = atbildes.get_nowait()
        except queue.Empty:
            return
        gaida.remove(funkcija)
        apstradat(dati)


def atjaunotDatus():
    pieprasit(db.nolasitPedejoMerijumu, raditMerijumu)
    logs.after(1000, atjaunotDatus)


def raditMerijumu(dati):

    if dati is not None:

        temperaturaLabel.config(
            text=formatetVertibu(dati["temperatura"], "°C")
        )

        gaismaLabel.config(
            text=formatetVertibu(dati["gaisma"], "%")
        )

        skanaLabel.config(
            text=formatetVertibu(dati["skana"], "%")
        )

        kvalitateLabel.config(
            text=f'{dati["kvalitate"]:.0f} %'
            if dati["kvalitate"] is not None
            else "Nav datu"
        )

        if dati["klatbutne"] is None:
            klatbutneLabel.config(text="Nav datu")

        elif dati["klatbutne"]:
            klatbutneLabel.config(text="Cilvēks ir klāt")

        else:
            klatbutneLabel.config(text="Cilvēks nav klāt")

        laiksLabel.config(
            text=f"Pēdējais mērījums: {dati['laiks']}"
        )

        savienojumaLabel.config(
            text="Dati saņemti",
            foreground="green"
        )

    else:

        savienojumaLabel.config(
            text="Nav pieejamu datu",
            foreground="red"
        )



def raditIestatijumus(dati):

    nosutitPoga.config(state="normal")
    if dati is not None:

        macibuIlgums.set(
            str(dati["macibu_ilgums"] // 60)
        )

        pauzesIlgums.set(
            str(dati["pauzes_ilgums"] // 60)
        )


def nosutitIestatijumus():

    try:

        macibas = int(macibuIlgums.get())
        pauze = int(pauzesIlgums.get())

        if not (1 <= macibas <= 99 and 1 <= pauze <= 99):

            raise ValueError

    except ValueError:

        statusLabel.config(
            text="Ievadi ilgumu no 1 līdz 99 minūtēm!",
            foreground="red"
        )

        return

    nosutitPoga.config(state="disabled")
    statusLabel.config(text="Nosūta…", foreground="gray")
    pieprasit(db.mainitIlgumus, raditRezultatu, macibas * 60, pauze * 60)


def raditRezultatu(rezultats):
    nosutitPoga.config(state="normal")

    if rezultats:

        statusLabel.config(
            text="Iestatījumi nosūtīti!",
            foreground="green"
        )

    else:

        statusLabel.config(
            text="Neizdevās nosūtīt iestatījumus!",
            foreground="red"
        )


# Vides statistika
vesture = []

def atjaunotGrafiku(event=None):
    nosaukums = grafikaIzvele.get()
    # Pēc grafika nosaukuma nosaka atbilstošo sensora atslēgu.
    sensors = grafikuVeidi[nosaukums]
    # Katram mērījumam izveido vērtību pāri.
    # Pirmā vērtība ir None, jo sākotnējais mērījums nav pieejams.
    # Otrā vērtība ir datubāzē saglabātais mērījums rinda[sensors].
    dati = [(None, rinda[sensors]) for rinda in vesture]
    grafiki.zimetGrafiku(grafikaCanvas, dati, nosaukums)


def atjaunotStatistiku():
    pieprasit(db.nolasitStatistiku, raditStatistiku)


def raditStatistiku(dati):
    if dati is None:
        statStatusLabel.config(text="Statistika nav pieejama")
        return
    for sensors, nosaukums in sensoruNosaukumi.items():
        statTabula.item(sensors, values=(
            nosaukums,
            formatetVertibu(dati[sensors + "_min"]),
            formatetVertibu(dati[sensors + "_avg"]),
            formatetVertibu(dati[sensors + "_max"])
        ))
    kvalitate = dati["videja_kvalitate"]
    statKvalitateLabel.config(text="Vidējā vides kvalitāte: " + (
        f"{kvalitate:.0f}%" if kvalitate is not None else "—"))
    statSkaitsLabel.config(text=f"Mērījumu skaits: {dati['merijumu_skaits']}")
    pieprasit(db.nolasitVesturi, raditVesturi, 60)


def raditVesturi(jaunieDati):
    global vesture
    if jaunieDati is None:
        statStatusLabel.config(text="Neizdevās nolasīt grafika datus")
        return
    vesture = jaunieDati
    statStatusLabel.config(text="Statistika atjaunota")
    atjaunotGrafiku()


def periodiskiAtjaunotStatistiku():
    if cilnes.select() == str(statPanelis):
        atjaunotStatistiku()
    logs.after(1000, periodiskiAtjaunotStatistiku)


def mainitCilni(event=None):
    if DB_ENABLED and cilnes.select() == str(statPanelis):
        atjaunotStatistiku()


# Grafiskā saskarne


logs = tk.Tk()

logs.title("Mācību asistents — attālinātā vadība")
logs.geometry("800x750")
logs.minsize(580, 600)

style = ttk.Style()
style.theme_use("clam")

cilnes = ttk.Notebook(logs)
cilnes.pack(fill="both", expand=True)
panelis = ttk.Frame(cilnes, padding=20)
statPanelis = ttk.Frame(cilnes, padding=20)
cilnes.add(panelis, text="Pārskats")
cilnes.add(statPanelis, text="Statistika")

ttk.Label(
    panelis,
    text="Attālinātā vadība",
    font=("Arial", 19, "bold")
).pack(pady=(0, 10))

savienojumaLabel = ttk.Label(
    panelis,
    text="Gaida savienojumu..."
)

savienojumaLabel.pack(pady=5)


# Sensoru dati

sensoruPanelis = ttk.LabelFrame(
    panelis,
    text="Sensoru dati",
    padding=12
)

sensoruPanelis.pack(fill="x", pady=10)


def izveidotRindu(nosaukums, rinda):

    ttk.Label(
        sensoruPanelis,
        text=nosaukums
    ).grid(row=rinda, column=0, sticky="w", pady=5)

    vertiba = ttk.Label(
        sensoruPanelis,
        text="—",
        font=("Arial", 11, "bold")
    )

    vertiba.grid(
        row=rinda,
        column=1,
        sticky="e",
        padx=15
    )

    return vertiba


sensoruPanelis.columnconfigure(1, weight=1)

temperaturaLabel = izveidotRindu("Temperatūra", 0)
gaismaLabel = izveidotRindu("Apgaismojums", 2)
skanaLabel = izveidotRindu("Troksnis", 3)
kvalitateLabel = izveidotRindu("Vides kvalitāte", 4)
klatbutneLabel = izveidotRindu("Klātbūtne", 5)

laiksLabel = ttk.Label(
    panelis,
    text="Pēdējais mērījums: —"
)

laiksLabel.pack()


# Attālinātie iestatījumi

iestatijumi = ttk.LabelFrame(
    panelis,
    text="Sesijas iestatījumi",
    padding=12
)

iestatijumi.pack(fill="x", pady=15)

macibuIlgums = tk.StringVar()
pauzesIlgums = tk.StringVar()

ttk.Label(
    iestatijumi,
    text="Mācību ilgums (min)"
).grid(row=0, column=0, sticky="w", pady=5)

ttk.Spinbox(
    iestatijumi,
    from_=1,
    to=99,
    textvariable=macibuIlgums,
    width=8
).grid(row=0, column=1, padx=15)

ttk.Label(
    iestatijumi,
    text="Pauzes ilgums (min)"
).grid(row=1, column=0, sticky="w", pady=5)

ttk.Spinbox(
    iestatijumi,
    from_=1,
    to=99,
    textvariable=pauzesIlgums,
    width=8
).grid(row=1, column=1, padx=15)

nosutitPoga = ttk.Button(
    iestatijumi,
    text="Nosūtīt iestatījumus",
    command=nosutitIestatijumus,
    state="disabled"
)
nosutitPoga.grid(row=2, column=0, columnspan=2, pady=10)

statusLabel = ttk.Label(panelis, text="")
statusLabel.pack()


# Statistikas cilne

ttk.Label(statPanelis, text="Vides statistika",
          font=("Arial", 19, "bold")).pack(pady=(0, 15))
statKvalitateLabel = ttk.Label(statPanelis, text="Vidējā vides kvalitāte: —")
statKvalitateLabel.pack(pady=5)
statSkaitsLabel = ttk.Label(statPanelis, text="Mērījumu skaits: —")
statSkaitsLabel.pack(pady=5)

sensoruNosaukumi = {
    "temperatura": "Temperatūra (°C)",
    "gaisma": "Apgaismojums (%)",
    "skana": "Troksnis (%)"
}
statTabula = ttk.Treeview(statPanelis,
    columns=("sensors", "min", "avg", "max"), show="headings", height=3)
for kolonna, nosaukums in (("sensors", "Sensors"), ("min", "Minimums"),
                           ("avg", "Vidējā"), ("max", "Maksimums")):
    statTabula.heading(kolonna, text=nosaukums)
    statTabula.column(kolonna, width=170 if kolonna == "sensors" else 100,
                      anchor="w" if kolonna == "sensors" else "center")
for sensors, nosaukums in sensoruNosaukumi.items():
    statTabula.insert("", "end", iid=sensors, values=(nosaukums, "—", "—", "—"))
statTabula.pack(fill="x", pady=15)

grafikuVeidi = {
    "Temperatūra (°C)": "temperatura",
    "Apgaismojums (%)": "gaisma",
    "Troksnis (%)": "skana",
    "Vides kvalitāte (%)": "kvalitate"
}
grafikaIzvele = tk.StringVar(value="Temperatūra (°C)")
grafikaIzvelne = ttk.Combobox(statPanelis, textvariable=grafikaIzvele,
    values=list(grafikuVeidi), state="readonly")
grafikaIzvelne.pack(pady=10)
grafikaIzvelne.bind("<<ComboboxSelected>>", atjaunotGrafiku)

grafikaCanvas = tk.Canvas(statPanelis, bg="#111827", height=280, highlightthickness=0)
grafikaCanvas.pack(fill="both", expand=True, pady=10)
grafikaCanvas.bind("<Configure>", atjaunotGrafiku)
ttk.Label(statPanelis, text="Zils: pēdējie 60 datubāzes mērījumi").pack()
ttk.Button(statPanelis, text="Atjaunot statistiku", command=atjaunotStatistiku,
           state="normal" if DB_ENABLED else "disabled").pack(pady=10)
statStatusLabel = ttk.Label(statPanelis, text="" if DB_ENABLED else "Datubāze nav aktivizēta")
statStatusLabel.pack()
cilnes.bind("<<NotebookTabChanged>>", mainitCilni)

# Programmas palaišana

if DB_ENABLED:

    threading.Thread(target=dbDarbinieks, daemon=True).start()
    apstradatAtbildes()
    pieprasit(db.nolasitIestatijumus, raditIestatijumus)
    atjaunotDatus()
    logs.after(1000, periodiskiAtjaunotStatistiku)

else:

    savienojumaLabel.config(
        text="Datubāze nav aktivizēta",
        foreground="red"
    )

logs.mainloop()