def zimetGrafiku(canvas, dati, nosaukums):

    canvas.delete("all")

    platums = canvas.winfo_width()
    augstums = canvas.winfo_height()

    if platums < 100 or augstums < 100:
        return

    kreisa = 55
    laba = platums - 20
    augsa = 35
    apaksa = augstums - 35

    canvas.create_text(
        platums / 2, 15,
        text=nosaukums,
        fill="white",
        font=("Arial", 12, "bold")
    )

    # No visiem vērtību pāriem izveido vienu sarakstu, izlaižot None.
    vertibas = [
        v for paris in dati
        for v in paris
        if v is not None
    ]
    
    if not vertibas:
        canvas.create_text(
            platums / 2,
            augstums / 2,
            text="Gaida sensoru datus...",
            fill="#94a3b8"
        )
        return

    minimums = min(vertibas)
    maksimums = max(vertibas)

    # Ja visas vērtības ir vienādas, paplašina diapazonu,
    # lai koordinātu aprēķinā izvairītos no dalīšanas ar nulli.
    if minimums == maksimums:
        minimums -= 1
        maksimums += 1

    # Horizontālās līnijas un vērtības
    for i in range(5):

        # Grafika augstumu sadala četros vienādos intervālos
        # un uz to robežām uzzīmē piecas horizontālas līnijas.
        y = augsa + (apaksa - augsa) * i / 4

        vertiba = maksimums - (
            maksimums - minimums
        ) * i / 4

        canvas.create_line(
            kreisa, y, laba, y,
            fill="#374151"
        )

        canvas.create_text(
            kreisa - 8, y,
            text=f"{vertiba:.1f}",
            fill="#94a3b8",
            anchor="e"
        )

    # Grafika līnijas
    for indekss, krasa in (
        (0, "#94a3b8"),
        (1, "#38bdf8")
    ):

        ieprieksejaisPunkts = None

        for i, paris in enumerate(dati):

            vertiba = paris[indekss]

            if vertiba is None:
                # Pārtrauc līniju, lai tā nesavienotu punktus pāri datu iztrūkumam.
                ieprieksejaisPunkts = None
                continue

            # Punkta x koordinātu aprēķina pēc tā indeksa,
            # lai punktus vienmērīgi izvietotu visā grafika platumā.
            # Funkcija max nodrošina, ka dalītājs ir vismaz 1.
            x = kreisa + (
                (laba - kreisa) * i /
                max(1, len(dati) - 1)
            )

            # Vērtību normalizē attiecībā pret diapazona robežām
            # un pārvērš par punkta y koordinātu.
            # Uz Canvas virsmas y koordināta pieaug virzienā uz leju.
            y = apaksa - (
                (vertiba - minimums) /
                (maksimums - minimums)
            ) * (apaksa - augsa)

            if ieprieksejaisPunkts is not None:

                canvas.create_line(
                    ieprieksejaisPunkts[0],
                    ieprieksejaisPunkts[1],
                    x, y,
                    fill=krasa,
                    width=2
                )

            canvas.create_oval(
                x - 2, y - 2,
                x + 2, y + 2,
                fill=krasa,
                outline=""
            )

            ieprieksejaisPunkts = (x, y)

    canvas.create_text(
        kreisa, apaksa + 15,
        text="Vecākie dati",
        fill="#94a3b8",
        anchor="w"
    )

    canvas.create_text(
        laba, apaksa + 15,
        text="Jaunākie dati",
        fill="#94a3b8",
        anchor="e"
    )