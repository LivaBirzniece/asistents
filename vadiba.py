from config import *

if not TEST_MODE:
    import RPi.GPIO as GPIO
    from gpiozero import RotaryEncoder

encoder = None
ieprieksejieSoli = 0



# Vadības ierīču inicializēšana
def inicializetVadibu():
    global encoder, ieprieksejieSoli

    if TEST_MODE:
        return

    GPIO.setmode(GPIO.BCM)

    # Atsevišķā poga
    GPIO.setup(BUTTON, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    # Rotācijas enkoders
    encoder = RotaryEncoder(
        a=ENCODER_CLK,
        b=ENCODER_DT,
        max_steps=0
    )

    ieprieksejieSoli = encoder.steps

    # Rotācijas enkodera poga
    GPIO.setup(ENCODER_SW, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    # Pieskāriena sensors
    GPIO.setup(TOUCH, GPIO.IN)

def nolasitTouch():
    if TEST_MODE:
        return False

    return GPIO.input(TOUCH) == GPIO.HIGH

# Atsevišķās pogas nolasīšana
def nolasitPogu():
    if TEST_MODE:
        return False

    return GPIO.input(BUTTON) == GPIO.LOW


# Rotācijas enkodera pagrieziena noteikšana
def nolasitRotaciju():
    global ieprieksejieSoli

    if TEST_MODE or encoder is None:
        return 0

    pasreizejieSoli = encoder.steps

    # Katrā izsaukumā apstrādā vienu soli, pat ja enkoders pagriezts par vairākiem.
    if pasreizejieSoli > ieprieksejieSoli:
        ieprieksejieSoli += 1
        return 1

    elif pasreizejieSoli < ieprieksejieSoli:
        ieprieksejieSoli -= 1
        return -1

    return 0

# Rotācijas enkodera pogas stāvokļa nolasīšana
def nolasitEncoderPogu():
    if TEST_MODE:
        return False

    return GPIO.input(ENCODER_SW) == GPIO.LOW

def aizvertVadibu():
    global encoder

    if encoder is not None:
        encoder.close()
        encoder = None