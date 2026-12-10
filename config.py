from pathlib import Path

TEST_MODE = True

# Kameras iestatījumi
CAMERA_INDEX = 0
CONFIDENCE = 0.5
PROMBUTNES_LIMITS = 15
SHOW_CAMERA = True

BASE_DIR = Path(__file__).resolve().parent

# MCP3008 Nr. 1
GAISMA = 0
SKANA = 1

# MCP3008 Nr. 2
TEMPERATURA = 0
# NTC termistora parametri
NTC_R0 = 10000
NTC_BETA = 3950
NTC_T0 = 298.15

NTC_R_POT = 20000
NTC_R_SERIES = 1500

# Digitālie sensori
DHT11 = 7
BUTTON = 16

ENCODER_CLK = 11
ENCODER_DT = 13
ENCODER_SW = 15

# Indikatori
BUZZER = 12

LED_RED = 33
LED_GREEN = 35
LED_BLUE = 37

TM1637_CLK = 29
TM1637_DIO = 31

LCD_ADDRESS = 0x27

# Mācību sesijas iestatījumi
MACIBU_LAIKS = 25 * 60
PAUZES_LAIKS = 5 * 60