import json
from config import BASE_DIR

# Izveido ceļu uz JSON failu projekta mapē.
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

        # Iestatījumus vispirms ieraksta pagaidu failā, lai rakstīšanas
        # kļūdas gadījumā saglabātu esošo iestatījumu failu.
        pagaiduFails = FAILS.with_suffix(".tmp")

        with open(pagaiduFails, "w", encoding="utf-8") as fails:

            # Python vārdnīcu pārveido JSON formātā.
            # Parametrs indent=4 katram līmenim pievieno četru atstarpju atkāpi.
            json.dump(dati, fails, indent=4)

        pagaiduFails.replace(FAILS)
        return True
    except OSError as e:

        print("Iestatījumu saglabāšanas kļūda:", e)
        return False

def nolasitIestatijumus():

    try:

        with open(FAILS, "r", encoding="utf-8") as fails:

            dati = json.load(fails)

        # Pārbauda, vai nolasītie dati ir vārdnīca.
        if not isinstance(dati, dict):
            return {}

        derigieDati = {}

        for atslega in ("macibu_ilgums", "pauzes_ilgums"):

            vertiba = dati.get(atslega)

            # Pārbauda, vai ilgums ir vesels skaitlis.
            if type(vertiba) is int and 60 <= vertiba <= 5940:

                derigieDati[atslega] = vertiba

        for atslega in (
            "taimera_skana",
            "vides_bridinajumi",
            "bridinajumu_skana"
        ):

            vertiba = dati.get(atslega)

            # Skaņas un brīdinājumu iestatījumiem pieļaujamas
            # tikai loģiskās vērtības True un False.
            if isinstance(vertiba, bool):

                derigieDati[atslega] = vertiba

        return derigieDati

    except (OSError, ValueError):

        return {}