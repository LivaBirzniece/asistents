from config import *

if DB_ENABLED:
    import mysql.connector


# Savienojums ar datubāzi
def savienoties():

    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        connection_timeout=3
    )


# Datubāzes tabulu izveide
def inicializetDatubazi():

    if not DB_ENABLED:
        return

    db = None

    try:

        db = savienoties()
        cursor = db.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS merijumi (
                id INT AUTO_INCREMENT PRIMARY KEY,
                laiks DATETIME DEFAULT CURRENT_TIMESTAMP,
                temperatura FLOAT,
                mitrums FLOAT,
                gaisma FLOAT,
                skana FLOAT,
                klatbutne BOOLEAN,
                kvalitate FLOAT,
                temperatura_statuss VARCHAR(15),
                mitrums_statuss VARCHAR(15),
                gaisma_statuss VARCHAR(15),
                skana_statuss VARCHAR(15)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS iestatijumi (
                id INT PRIMARY KEY,
                macibu_ilgums INT,
                pauzes_ilgums INT,
                taimera_skana BOOLEAN,
                vides_bridinajumi BOOLEAN,
                bridinajumu_skana BOOLEAN,
                atjaunots DATETIME
                    DEFAULT CURRENT_TIMESTAMP
                    ON UPDATE CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bridinajumi (
                id INT AUTO_INCREMENT PRIMARY KEY,
                laiks DATETIME DEFAULT CURRENT_TIMESTAMP,
                problema VARCHAR(100)
            )
        """)
        cursor.execute("""
            INSERT IGNORE INTO iestatijumi (
                id,
                macibu_ilgums,
                pauzes_ilgums,
                taimera_skana,
                vides_bridinajumi,
                bridinajumu_skana
            )
            VALUES (1, %s, %s, %s, %s, %s)
        """, (
            MACIBU_LAIKS,
            PAUZES_LAIKS,
            TAIMERA_SKANA,
            VIDES_BRIDINAJUMI,
            BRIDINAJUMU_SKANA
        ))
        db.commit()

        print("Datubāze inicializēta!")

    except Exception as e:

        print("Datubāzes kļūda:", e)

    finally:

        if db is not None:
            db.close()


# Sensoru datu nosūtīšana
def saglabatMerijumu(dati, kvalitate, datuKvalitate):

    if not DB_ENABLED:
        return

    db = None

    try:

        db = savienoties()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO merijumi (
                temperatura,
                mitrums,
                gaisma,
                skana,
                klatbutne,
                kvalitate,
                temperatura_statuss,
                mitrums_statuss,
                gaisma_statuss,
                skana_statuss
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
        """, (
            dati.get("temperatura"),
            dati.get("mitrums"),
            dati.get("gaisma"),
            dati.get("skana"),
            dati.get("klatbutne"),
            kvalitate,
            datuKvalitate.get("temperatura"),
            datuKvalitate.get("mitrums"),
            datuKvalitate.get("gaisma"),
            datuKvalitate.get("skana")
        ))

        db.commit()

    except Exception as e:

        print("Mērījuma saglabāšanas kļūda:", e)

    finally:

        if db is not None:
            db.close()

# Iestatījumu nosūtīšana uz datubāzi
def saglabatIestatijumus(
    macibuIlgums,
    pauzesIlgums,
    taimeraSkana,
    videsBridinajumi,
    bridinajumuSkana
):

    if not DB_ENABLED:
        return

    db = None

    try:

        db = savienoties()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO iestatijumi (
                id,
                macibu_ilgums,
                pauzes_ilgums,
                taimera_skana,
                vides_bridinajumi,
                bridinajumu_skana
            )
            VALUES (1, %s, %s, %s, %s, %s)

            ON DUPLICATE KEY UPDATE
                macibu_ilgums = VALUES(macibu_ilgums),
                pauzes_ilgums = VALUES(pauzes_ilgums),
                taimera_skana = VALUES(taimera_skana),
                vides_bridinajumi = VALUES(vides_bridinajumi),
                bridinajumu_skana = VALUES(bridinajumu_skana)
        """, (
            macibuIlgums,
            pauzesIlgums,
            taimeraSkana,
            videsBridinajumi,
            bridinajumuSkana
        ))

        db.commit()

    except Exception as e:

        print("Iestatījumu saglabāšanas kļūda:", e)

    finally:

        if db is not None:
            db.close()


# Iestatījumu saņemšana no datubāzes
def nolasitIestatijumus():

    if not DB_ENABLED:
        return None

    db = None

    try:

        db = savienoties()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM iestatijumi
            WHERE id = 1
        """)

        return cursor.fetchone()

    except Exception as e:

        print("Iestatījumu nolasīšanas kļūda:", e)

        return None

    finally:

        if db is not None:
            db.close()


# Kritisko brīdinājumu saglabāšana
def saglabatBridinajumu(problema):

    if not DB_ENABLED:
        return

    db = None

    try:

        db = savienoties()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO bridinajumi (problema)
            VALUES (%s)
        """, (problema,))

        db.commit()

    except Exception as e:

        print("Brīdinājuma saglabāšanas kļūda:", e)

    finally:

        if db is not None:
            db.close()

#----remote.py
def nolasitPedejoMerijumu():

    if not DB_ENABLED:
        return None

    db = None

    try:

        db = savienoties()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM merijumi
            ORDER BY id DESC
            LIMIT 1
        """)

        return cursor.fetchone()

    except Exception as e:

        print("Mērījuma nolasīšanas kļūda:", e)
        return None

    finally:

        if db is not None:
            db.close()

def mainitIlgumus(macibuIlgums, pauzesIlgums):

    if not DB_ENABLED:
        return False

    db = None

    try:

        db = savienoties()
        cursor = db.cursor()

        cursor.execute("""
            UPDATE iestatijumi
            SET macibu_ilgums = %s,
                pauzes_ilgums = %s
            WHERE id = 1
        """, (
            macibuIlgums,
            pauzesIlgums
        ))

        if cursor.rowcount == 0:

            cursor.execute("""
                SELECT id
                FROM iestatijumi
                WHERE id = 1
            """)

            if cursor.fetchone() is None:
                db.rollback()
                return False

        db.commit()

        return True

    except Exception as e:

        print("Iestatījumu maiņas kļūda:", e)
        return False

    finally:

        if db is not None:
            db.close()