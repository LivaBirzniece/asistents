from config import *
import threading
import time

# Bloķēšanas mehānisms neļauj vairākiem pavedieniem vienlaikus atskaņot skaņu.
buzzerLock = threading.Lock()

if not TEST_MODE:
    import RPi.GPIO as GPIO
    from RPLCD.i2c import CharLCD
    import tm1637

lcd = None
displejs = None
pazinojumsAktivs = False

def inicializetIndikatorus():
    if TEST_MODE:
        return
    # GPIO kontaktus numurē pēc BCM shēmas.
    GPIO.setmode(GPIO.BCM)

    GPIO.setup(
        BUZZER,
        GPIO.OUT,
        initial=GPIO.HIGH if BUZZER_ACTIVE_LOW else GPIO.LOW
    )   

    GPIO.setup(LED_RED, GPIO.OUT, initial=GPIO.HIGH)
    GPIO.setup(LED_GREEN, GPIO.OUT, initial=GPIO.HIGH)
    GPIO.setup(LED_BLUE, GPIO.OUT, initial=GPIO.HIGH)


def vaditLED(kvalitate):
    if TEST_MODE:
        return

    # Izslēdz visas krāsas
    GPIO.output(LED_RED, GPIO.HIGH)
    GPIO.output(LED_GREEN, GPIO.HIGH)
    GPIO.output(LED_BLUE, GPIO.HIGH)

    if kvalitate is None:
        return

    elif kvalitate >= 80:
        # Zaļš
        GPIO.output(LED_GREEN, GPIO.LOW)

    elif kvalitate >= 60:
        # Dzeltens
        GPIO.output(LED_RED, GPIO.LOW)
        GPIO.output(LED_GREEN, GPIO.LOW)

    else:
        # Sarkans
        GPIO.output(LED_RED, GPIO.LOW)


def skanasSignals(logs):

    if TEST_MODE:
        try:
            import winsound
        except ImportError:
            logs.bell()
            return

        threading.Thread(
            target=winsound.Beep,
            args=(1000, 500),
            daemon=True
        ).start()

        return

    # Mēģina iegūt slēdzeni bez gaidīšanas.
    # Ja signāls jau skan, funkcija beidz darbu.
    if not buzzerLock.acquire(blocking=False):
        return

    def atskanot():
        pwm = None

        ieslegts = GPIO.LOW if BUZZER_ACTIVE_LOW else GPIO.HIGH
        izslegts = GPIO.HIGH if BUZZER_ACTIVE_LOW else GPIO.LOW

        try:
            if BUZZER_PASSIVE:
                # Pasīvajam skaņas devējam ģenerē PWM signālu.
                pwm = GPIO.PWM(BUZZER, BUZZER_FREQUENCY)
                pwm.start(50)
            else:
                GPIO.output(BUZZER, ieslegts)

            time.sleep(BUZZER_DURATION)

        finally:
            try:
                if pwm is not None:
                    pwm.stop()

                GPIO.output(BUZZER, izslegts)
            finally:
                # Atbrīvo slēdzeni, lai varētu atskaņot
                # nākamo skaņas signālu.
                buzzerLock.release()

    # Skaņu atskaņo atsevišķā pavedienā, lai neaizkavētu
    # grafiskās saskarnes un taimera darbību.
    # Parametrs daemon ļauj programmai beigt darbu, negaidot šo pavedienu.
    threading.Thread(
        target=atskanot,
        daemon=True
    ).start()

 # LCD inicializēšana
def inicializetLCD():
    global lcd

    if TEST_MODE:
        return

    try:
        lcd = CharLCD(
            i2c_expander="PCF8574",
            address=LCD_ADDRESS,
            port=1,
            cols=16,
            rows=2
        )

        lcd.clear()

    except OSError as e:
        print("LCD inicializacijas kluda:", e)
        lcd = None


# Teksta attēlošana uz LCD
def raditLCD(pirmaRinda, otraRinda="", piespiedu=False):
    global lcd

    if TEST_MODE or lcd is None:
        return

    if pazinojumsAktivs and not piespiedu:
        return

    try:
        lcd.cursor_pos = (0, 0)
        lcd.write_string(pirmaRinda[:16].ljust(16))

        lcd.cursor_pos = (1, 0)
        lcd.write_string(otraRinda[:16].ljust(16))

    except OSError as e:
        print("LCD rakstisanas kluda:", e)
        lcd = None

# LCD notīrīšana
def notiritLCD():
    global lcd

    if TEST_MODE or lcd is None:
        return

    try:
        lcd.clear()

    except OSError as e:
        print("LCD tirisanas kluda:", e)
        lcd = None

# TM1637 inicializēšana
def inicializetTM1637():
    global displejs

    if TEST_MODE:
        return

    displejs = tm1637.TM1637(
        clk=TM1637_CLK,
        dio=TM1637_DIO
    )

    displejs.brightness(2)
    displejs.write([0, 0, 0, 0])

# Laika attēlošana
def raditTM1637(atlikusaisLaiks):
    if TEST_MODE:
        return

    atlikusaisLaiks = max(0, min(5999, atlikusaisLaiks))  # Displejā var parādīt līdz 99 minūtēm un 59 sekundēm.

    minutes = atlikusaisLaiks // 60
    sekundes = atlikusaisLaiks % 60

    displejs.numbers(minutes, sekundes)


# Displeja nodzēšana
def izslegtTM1637():
    if TEST_MODE:
        return

    displejs.write([0, 0, 0, 0])