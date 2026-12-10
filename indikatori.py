from config import *

if not TEST_MODE:
    import RPi.GPIO as GPIO


def inicializetIndikatorus():
    if TEST_MODE:
        return

    GPIO.setmode(GPIO.BOARD)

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
        logs.bell()
        return

    pwm = GPIO.PWM(BUZZER, 1000)
    pwm.start(50)

    logs.after(500, pwm.stop)