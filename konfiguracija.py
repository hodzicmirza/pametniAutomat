# konfiguracija.py

# --- 1. ZASEBNI SPI INTERFEJSI (SD KARTICA I TFT EKRAN) ---
# SD Kartica koristi softverski SPI na slobodnim pinovima 32 i 33, a MISO dijeli sa TFT-om
SD_SCK = 32
SD_MOSI = 33
SD_MISO = 19
SD_CS = 15

# TFT Ekran koristi brzi hardverski SPI (HSPI/SPI(2))
TFT_SCK = 18
TFT_MOSI = 23
TFT_MISO = 19
TFT_CS = 5
TFT_DC = 2
TFT_RST = 4

# --- 3. SENZORI KOVANICA (FOTOOTPORNICI) ---
LDR_1KM_PIN = 26
LDR_2KM_PIN = 27

# --- 4. DHT SENZOR I PIEZO ZUJALICA ---
# DHT na pin 13 (sada slobodan jer je TFT_RST na 4)
DHT_PIN = 13
BUZZER_PIN = 12

# --- 5. SERVO MOTORI (4 komada) ---
SERVO_1_PIN = 25
SERVO_2_PIN = 21
SERVO_3_PIN = 14
SERVO_4_PIN = 22

# --- 6. ULTRASONICNI SENZOR (HC-SR04) ---
ULTRASONIC_TRIG = 17
ULTRASONIC_ECHO = 16

# === MREŽA ===
AP_SSID = "PametniAutomat"
AP_PASS = "us2026-TIM10"

WIFI_SSID = "Lab220"
WIFI_PASS = "lab220lozinka"
#WIFI_SSID = "Soba535"
#WIFI_PASS = "emzimiki"

#WIFI_SSID = "Redmi Note 12S"
#WIFI_PASS = "123456789M"

#WIFI_SSID = "emina"
#WIFI_PASS = "druga2023"

# === MQTT ===
MQTT_BROKER = "195.130.59.221"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "esp32_automat"

# Teme za komunikaciju
MQTT_TOPIC_KOMANDA = "automat/komanda"
MQTT_TOPIC_KUPOVINA = "automat/kupovina"
MQTT_TOPIC_STATUS = "automat/status"
MQTT_TOPIC_STANJE = "automat/stanje"
MQTT_TOPIC_NOVCANICE = "automat/novcanice"