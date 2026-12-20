from pathlib import Path

TEST_MODE = True

# Ja SOFTWARE_SPI ir True, otrajam ADC izmanto programmatūras SPI.
# Ja SOFTWARE_SPI ir False, abiem ADC izmanto aparatūras SPI0.
SOFTWARE_SPI = True

ADC2_CLK = 12
ADC2_DOUT = 25
ADC2_DIN = 20
ADC2_CS = 16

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

# Digitālie sensori un vadība
TOUCH = 24
BUTTON = 23

ENCODER_CLK = 17
ENCODER_DT = 27
ENCODER_SW = 22

# Indikatori
BUZZER = 18
BUZZER_ACTIVE_LOW = False
BUZZER_PASSIVE = True
BUZZER_FREQUENCY = 1000
BUZZER_DURATION = 0.5

LED_RED = 13
LED_GREEN = 19
LED_BLUE = 26

TM1637_CLK = 5
TM1637_DIO = 6

LCD_ADDRESS = 0x27

# Taimera iestatījumi
MACIBU_LAIKS = 25 * 60
PAUZES_LAIKS = 5 * 60
PAPILDU_LAIKS = 5 * 60

# Datu apstrādes algoritmu parametri
DELTA = 0.5
VIDEJAIS_N = 5

# Kritiskie vides apstākļi
KRITISKA_TEMP_MIN = 19
KRITISKA_TEMP_MAX = 29

KRITISKA_GAISMA_MIN = 15
KRITISKA_SKANA_MAX = 83

# Brīdinājumu iestatījumi
KRITISKIE_MERIJUMI = 3
BRIDINAJUMA_INTERVALS = 60
BRIDINAJUMA_ILGUMS = 3000

# Paziņojumu noklusējuma iestatījumi

TAIMERA_SKANA = True
VIDES_BRIDINAJUMI = True
BRIDINAJUMU_SKANA = True

# Datubāzes iestatījumi

DB_ENABLED = True

DB_HOST = "192.168.8.28"
DB_PORT = 3306
DB_USER = "asistents"
DB_PASSWORD = "Liva19801986"
DB_NAME = "macibu_asistents"

DB_INTERVALS = 10