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

# Datu izlīdzināšanas algoritms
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