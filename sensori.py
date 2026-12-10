import random
from config import *

if not TEST_MODE:
    import RPi.GPIO as GPIO
    import spidev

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
        return random.randint(200, 900)
    
    return read_analog_signal(GAISMA)


# Analogais skaņas sensors
def nolasitSkanu():
    if TEST_MODE:
        return random.randint(100, 800)

    return read_analog_signal(SKANA)


# Analogais temperatūras sensors
def nolasitTemperaturu():
    if TEST_MODE:
        return round(random.uniform(18, 28), 1)

    adc = read_analog_signal(TEMPERATURA, 1)

    # Vēl jāpievieno temperatūras
    # pārveidošanas formula

    return None


# Digitālais mitruma sensors - DHT11
def nolasitMitrumu():
    if TEST_MODE:
        return random.randint(30, 70)

    # Vēl jāpievieno DHT11 bibliotēka
    # un sensora nolasīšanas kods

    return None

# Visu sensoru datu nolasīšana
def nolasitSensorus(klatbutne=None):
    return {
        "temperatura": nolasitTemperaturu(),
        "mitrums": nolasitMitrumu(),
        "gaisma": nolasitGaismu(),
        "skana": nolasitSkanu(),
        "klatbutne": klatbutne
    }