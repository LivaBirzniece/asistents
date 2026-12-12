import tkinter as tk
from tkinter import ttk
import db

from config import DB_ENABLED


def formatetVertibu(vertiba, vieniba=""):

    if vertiba is None:
        return "Nav datu"

    return f"{vertiba:.1f} {vieniba}"


def atjaunotDatus():

    dati = db.nolasitPedejoMerijumu()

    if dati is not None:

        temperaturaLabel.config(
            text=formatetVertibu(dati["temperatura"], "°C")
        )

        mitrumsLabel.config(
            text=formatetVertibu(dati["mitrums"], "%")
        )

        gaismaLabel.config(
            text=formatetVertibu(dati["gaisma"], "ADC")
        )

        skanaLabel.config(
            text=formatetVertibu(dati["skana"], "ADC")
        )

        kvalitateLabel.config(
            text=formatetVertibu(dati["kvalitate"], "%")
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

    logs.after(10000, atjaunotDatus)


def ieladetIestatijumus():

    dati = db.nolasitIestatijumus()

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

    rezultats = db.mainitIlgumus(
        macibas * 60,
        pauze * 60
    )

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


# Grafiskā saskarne

logs = tk.Tk()

logs.title("Mācību asistents — attālinātā vadība")
logs.geometry("480x550")
logs.resizable(False, False)

style = ttk.Style()
style.theme_use("clam")

panelis = ttk.Frame(logs, padding=20)
panelis.pack(fill="both", expand=True)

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
mitrumsLabel = izveidotRindu("Mitrums", 1)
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

ttk.Button(
    iestatijumi,
    text="Nosūtīt iestatījumus",
    command=nosutitIestatijumus
).grid(row=2, column=0, columnspan=2, pady=10)

statusLabel = ttk.Label(panelis, text="")
statusLabel.pack()


# Programmas palaišana

if DB_ENABLED:

    ieladetIestatijumus()
    atjaunotDatus()

else:

    savienojumaLabel.config(
        text="Datubāze nav aktivizēta",
        foreground="red"
    )

logs.mainloop()