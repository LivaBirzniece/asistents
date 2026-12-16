import random
import time
import math
from config import *

if not TEST_MODE:
    import RPi.GPIO as GPIO
    import spidev
    import dht11


# ==========================================
# MCP3008 ADC
# ==========================================

def read_analog_signal(channel, device=0):
    spi = spidev.SpiDev()
    spi.open(0, device)
    spi.max_speed_hz = 1000000

    try:
        cmd = [1, (8 + channel) << 4, 0]
        response = spi.xfer2(cmd)

        adc_out = ((response[1] & 3) << 8) + response[2]

        return adc_out

    finally:
        spi.close()

# Analogais gaismas sensors
def nolasitGaismu():
    if TEST_MODE:
        return random.randint(20, 90)
    
    adc = read_analog_signal(GAISMA)

    gaisma = (1023 - adc) * 100 / 1023

    return round(gaisma, 1)


# Analogais skaņas sensors
def nolasitSkanu():
    if TEST_MODE:
        return random.randint(10, 80)

    spi = spidev.SpiDev()
    spi.open(0, 0)
    spi.max_speed_hz = 1000000

    minimums = 1023
    maksimums = 0

    sakums = time.monotonic()

    try:
        while time.monotonic() - sakums < 0.05:

            cmd = [1, (8 + SKANA) << 4, 0]
            response = spi.xfer2(cmd)

            vertiba = ((response[1] & 3) << 8) + response[2]

            if vertiba < minimums:
                minimums = vertiba

            if vertiba > maksimums:
                maksimums = vertiba

        amplituda = maksimums - minimums

        return round(amplituda * 100 / 1023, 1)

    finally:
        spi.close()

# Analogais temperatūras sensors KY-028
def nolasitTemperaturu():

    if TEST_MODE:
        return round(random.uniform(18, 28), 1)

    adc = read_analog_signal(TEMPERATURA, 1)

    # Nederīgas ADC vērtības pārbaude
    if adc <= 0 or adc >= 1023:
        return None

    # Termistora pretestības aprēķins
    pretestiba = (
        NTC_R_POT * adc / (1023 - adc)
        - NTC_R_SERIES
    )

    if pretestiba <= 0:
        return None

    # Temperatūras aprēķins Kelvinos
    kelvini = 1 / (
        1 / NTC_T0
        + math.log(pretestiba / NTC_R0) / NTC_BETA
    )

    # Pārveidošana Celsija grādos
    temperatura = kelvini - 273.15

    return round(temperatura, 1)

# Digitālais mitruma sensors - DHT11
def nolasitMitrumu():
    if TEST_MODE:
        return random.randint(30, 70)

    sensors = dht11.DHT11(pin=DHT11)
    rezultats = sensors.read()

    if rezultats.is_valid():
        return rezultats.humidity

    return None

def drosiNolasitSensoru(funkcija, nosaukums):

    try:
        return funkcija()

    except Exception as e:

        print(f"Sensora {nosaukums} kļūda: {e}")

        return None
    
# Visu sensoru datu nolasīšana
def nolasitSensorus(klatbutne=None):  #klatbutne=none ir lai varetu izsaukt funkciju ari ja cilveka klatbutne nav pieejama

    return {
        "temperatura": drosiNolasitSensoru(
            nolasitTemperaturu,
            "Temperatūra"
        ),

        "mitrums": drosiNolasitSensoru(
            nolasitMitrumu,
            "Mitrums"
        ),

        "gaisma": drosiNolasitSensoru(
            nolasitGaismu,
            "Apgaismojums"
        ),

        "skana": drosiNolasitSensoru(
            nolasitSkanu,
            "Troksnis"
        ),

        "klatbutne": klatbutne
    }