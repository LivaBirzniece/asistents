import json
from config import BASE_DIR

FAILS = BASE_DIR / "iestatijumi.json"


def saglabatIestatijumus(
    macibuIlgums,
    pauzesIlgums,
    taimeraSkana,
    videsBridinajumi,
    bridinajumuSkana
):

    dati = {
        "macibu_ilgums": macibuIlgums,
        "pauzes_ilgums": pauzesIlgums,
        "taimera_skana": taimeraSkana,
        "vides_bridinajumi": videsBridinajumi,
        "bridinajumu_skana": bridinajumuSkana
    }

    try:

        pagaiduFails = FAILS.with_suffix(".tmp")

        with open(pagaiduFails, "w", encoding="utf-8") as fails:

            json.dump(dati, fails, indent=4)

        pagaiduFails.replace(FAILS)

    except OSError as e:

        print("Iestatījumu saglabāšanas kļūda:", e)


def nolasitIestatijumus():

    try:

        with open(FAILS, "r", encoding="utf-8") as fails:

            dati = json.load(fails)

        if not isinstance(dati, dict):
            return {}

        derigieDati = {}

        for atslega in ("macibu_ilgums", "pauzes_ilgums"):

            vertiba = dati.get(atslega)

            if type(vertiba) is int and 60 <= vertiba <= 5940:

                derigieDati[atslega] = vertiba

        for atslega in (
            "taimera_skana",
            "vides_bridinajumi",
            "bridinajumu_skana"
        ):

            vertiba = dati.get(atslega)

            if isinstance(vertiba, bool):

                derigieDati[atslega] = vertiba

        return derigieDati

    except (OSError, ValueError):

        return {}