from config import *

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
    
    GPIO.setmode(GPIO.BCM)

    GPIO.setup(BUZZER, GPIO.OUT, initial=GPIO.LOW)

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
        import winsound
        import threading

        threading.Thread(
            target=winsound.Beep,
            args=(1000, 500),
            daemon=True
        ).start()

        return

    pwm = GPIO.PWM(BUZZER, 1000)
    pwm.start(50)

    logs.after(500, pwm.stop)

 # LCD inicializēšana
def inicializetLCD():
    global lcd

    if TEST_MODE:
        return

    lcd = CharLCD(
        i2c_expander="PCF8574",
        address=LCD_ADDRESS,
        port=1,
        cols=16,
        rows=2
    )

    lcd.clear()


# Teksta attēlošana uz LCD
def raditLCD(pirmaRinda, otraRinda="", piespiedu=False):

    if TEST_MODE or lcd is None:
        return

    if pazinojumsAktivs and not piespiedu:
        return

    lcd.cursor_pos = (0, 0)
    lcd.write_string(pirmaRinda[:16].ljust(16))  #:16 ierobezo tekstu lidz 16 simboliem .ljust aizpilda tuksas vietas ar atstarpem

    lcd.cursor_pos = (1, 0)
    lcd.write_string(otraRinda[:16].ljust(16))


# LCD notīrīšana
def notiritLCD():
    if TEST_MODE or lcd is None:
        return

    lcd.clear()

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

    atlikusaisLaiks = max(0, min(5999, atlikusaisLaiks)) #5999 - nelauj parsniegt 5999 sekundes

    minutes = atlikusaisLaiks // 60
    sekundes = atlikusaisLaiks % 60

    displejs.numbers(minutes, sekundes)


# Displeja nodzēšana
def izslegtTM1637():
    if TEST_MODE:
        return

    displejs.write([0, 0, 0, 0])