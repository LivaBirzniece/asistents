from config import *

if not TEST_MODE:
    import RPi.GPIO as GPIO

ieprieksejaisCLK = None


# Vadības ierīču inicializēšana
def inicializetVadibu():
    global ieprieksejaisCLK

    if TEST_MODE:
        return

    GPIO.setmode(GPIO.BCM)

    # Atsevišķā poga
    GPIO.setup(BUTTON, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    GPIO.setup(TOUCH, GPIO.IN)

    # Rotary encoder
    GPIO.setup(ENCODER_CLK, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    GPIO.setup(ENCODER_DT, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    GPIO.setup(ENCODER_SW, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    ieprieksejaisCLK = GPIO.input(ENCODER_CLK)

def nolasitTouch():
    if TEST_MODE:
        return False

    return GPIO.input(TOUCH) == GPIO.HIGH

# Atsevišķās pogas nolasīšana
def nolasitPogu():
    if TEST_MODE:
        return False

    return GPIO.input(BUTTON) == GPIO.LOW


# Rotary encoder pagriešanas noteikšana
def nolasitRotaciju():
    global ieprieksejaisCLK

    if TEST_MODE:
        return 0

    clk = GPIO.input(ENCODER_CLK)
    dt = GPIO.input(ENCODER_DT)

    virziens = 0

    if clk != ieprieksejaisCLK and clk == GPIO.LOW:
        if dt != clk:
            virziens = 1
        else:
            virziens = -1

    ieprieksejaisCLK = clk

    return virziens


# Rotary encoder pogas nolasīšana
def nolasitEncoderPogu():
    if TEST_MODE:
        return False

    return GPIO.input(ENCODER_SW) == GPIO.LOW