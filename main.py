import time
import json
import machine
import konfiguracija as config
from hardver import Zujalica, ServoMotor, DCMotor, DetektorKovanica, TFTEkran, UltrasonicSenzor, DHTSenzor
from pohrana import Pohrana
from mreza import WebSistem
from mqtt_klijent import MqttMenadzer

print("="*40)
print(" INICIJALIZACIJA PAMETNOG AUTOMATA")
print("="*40)

# --- GLOBALNE VARIJABLE ---
ubaceni_novac = 0.0

# --- KOMPONENTE ---
zujalica = Zujalica(config.BUZZER_PIN)
zujalica.sviraj(200)
time.sleep(1.0)  # Stabilizacija nakon buzzera

servo1 = DCMotor(config.SERVO_1_PIN, active_high=True, trajanje_izbacivanja=1.0)  # Pin 25: Active HIGH (za Proizvod 1) - okretanje 1.0s (pola sekunde duze)
servo2 = DCMotor(config.SERVO_2_PIN, active_high=False)  # Pin 21: Active LOW (za Proizvod 2) - okretanje standardno 0.5s
servo3 = DCMotor(config.SERVO_3_PIN, active_high=True, trajanje_izbacivanja=1.0)   # Pin 14: Active HIGH (za Proizvod 3) - okretanje 1.0s (pola sekunde duze)
servo4 = ServoMotor(config.SERVO_4_PIN)
time.sleep(1.0)  # Stabilizacija nakon motora

detektor_kovanica = DetektorKovanica(config.LDR_1KM_PIN, config.LDR_2KM_PIN)
detektor_kovanica.kalibrisi()  # Kalibracija pod laserima na samom pocetku
ultrasonic = UltrasonicSenzor(config.ULTRASONIC_TRIG, config.ULTRASONIC_ECHO)
dht_senzor = DHTSenzor(config.DHT_PIN)
trenutna_temp = 24.5
time.sleep(1.0)  # Stabilizacija nakon senzora i trake

# Bitno: Svi CS (Chip Select) pinovi moraju biti HIGH (ugašeni) prije paljenja SPI-a
tft_cs = machine.Pin(config.TFT_CS, machine.Pin.OUT, value=1)
sd_cs = machine.Pin(config.SD_CS, machine.Pin.OUT, value=1)

# Inicijalizujemo softverski SPI za SD karticu na pinu 32 (SCK), 33 (MOSI) i 19 (MISO)
miso_pin = machine.Pin(config.SD_MISO, machine.Pin.IN, machine.Pin.PULL_UP)
spi_sd = machine.SoftSPI(baudrate=1000000, polarity=0, phase=0,
                         sck=machine.Pin(config.SD_SCK),
                         mosi=machine.Pin(config.SD_MOSI),
                         miso=miso_pin)
time.sleep(1.0)  # Stabilizacija nakon podizanja SPI-a

# SD Kartica i Pohrana (Inicijaliziramo PRVO)
import sdcard, os

sd_putanja = "."
for pokusaj in range(3):
    try:
        sd = sdcard.SDCard(spi_sd, sd_cs)
        # Zbog Thonny soft-reboota, moramo osloboditi VFS tabelu prije novog mounta
        try: os.umount('/sd') 
        except: pass
        
        os.mount(sd, '/sd')
        print(f"SD Kartica montirana uspjesno (Iz {pokusaj+1}. pokusaja!)")
        sd_putanja = "/sd"
        break
    except Exception as e:
        print(f"Greska pri montiranju ({pokusaj+1}. pokusaj):", e)
        time.sleep(1.0)  # Povecani delay izmedju pokusaja

if sd_putanja == ".":
    print("Koristim internu memoriju za bazu.")

# OBAVEZNO OSLOBAĐAMO SD KARTICU SA MAGISTRALE!
sd_cs.value(1)
time.sleep(1.0)  # Odmor nakon gasenja SD CS

# Postavljamo stabilnu brzinu za SD karticu na 1 MHz nakon inicijalizacije
if sd_putanja == "/sd":
    try:
        spi_sd.init(baudrate=1000000)
    except:
        pass

# Inicijalizujemo zaseban hardverski SPI(2) za TFT ekran (HSPI/VSPI) na pinovima 18 (SCK) i 23 (MOSI)
tft_sck = machine.Pin(config.TFT_SCK)
tft_mosi = machine.Pin(config.TFT_MOSI)
tft_miso = machine.Pin(config.TFT_MISO)
spi_tft = machine.SPI(2, baudrate=40000000, polarity=0, phase=0,
                      bits=8, firstbit=machine.SPI.MSB,
                      sck=tft_sck, mosi=tft_mosi, miso=tft_miso)

tft_rst = getattr(config, 'TFT_RST', None)
tft = TFTEkran(spi_tft, config.TFT_CS, config.TFT_DC, rst=tft_rst)
time.sleep(1.0)  # Odmor nakon inicijalizacije ekrana

if sd_putanja == ".":
    tft.prikazi_poruku("FATALNA GRESKA", "SD kartica nije\npronadjena!\n\nMolimo ubacite SD\nkarticu i restartujte\nuredjaj.")
    print("FATALNA GRESKA: SD kartica nije montirana. Rad je obustavljen!")
    while True:
        machine.idle()

pohrana = Pohrana(sd_putanja, spi_objekt=spi_sd, tft_baudrate=1000000)
time.sleep(1.0)  # Odmor nakon ucitavanja baze podataka

if sd_putanja == "/sd":
    print("========================================")
    print(" SADRZAJ SD KARTICE:")
    try:
        print(os.listdir("/sd"))
    except Exception as e:
        print("Greska pri listanju SD kartice:", e)
    print("========================================")

# Mreža i Web
def refill_callback_funkcija():
    print("[REFIL] Zalihe su dopunjene sa veba, osvjezavam ekran i MQTT stanje...")
    azuriraj_meni_i_zapisti(sviraj=True)
    if 'mqtt' in globals() and mqtt.povezan:
        mqtt.objavi(config.MQTT_TOPIC_STANJE, dobavi_stanje_rjecnik())

web = WebSistem(pohrana, refill_callback=refill_callback_funkcija)
web.pokreni_ap()       # Mod 1: Pravi svoju mrežu (PametniAutomat)
time.sleep(1.0)          # Pauza da se izbjegne Wifi Internal State Error
web.povezi_na_wifi()   # Mod 2: Spaja se na kućnu mrežu (Soba535)
time.sleep(1.0)
def sinhronizuj_vrijeme():
        
    # Pokusaj 2: Preko standardnog NTP-a + rucni pomak za UTC+2
    try:
        import ntptime
        import machine
        print("Pokusavam sinhronizovati vrijeme preko NTP-a...")
        ntptime.settime()
        
        # NTP nam postavlja RTC u UTC. Prebacujemo ga rucno u lokalno vrijeme (dodajemo 2 sata)
        import time as t_mod
        lokalno_sek = t_mod.time() + 7200 # 2 sata = 7200 sekundi
        l = t_mod.localtime(lokalno_sek)
        rtc = machine.RTC()
        rtc.datetime((l[0], l[1], l[2], 0, l[3], l[4], l[5], 0))
        print("Vrijeme uspjesno podeseno na lokalno preko NTP-a (UTC+2)!")
        return True
    except Exception as e:
        print("NTP sinhronizacija neuspjesna:", e)
    return False

sinhronizuj_vrijeme()
time.sleep(1.0)
web.pokreni_server()
time.sleep(1.0)  # Odmor nakon podizanja servera

# Pomocna funkcija za ispravan prikaz bosanskih slova na ekranu
def ukloni_kvacice(txt):
    m = {'č':'c', 'ć':'c', 'š':'s', 'đ':'dj', 'ž':'z', 'Č':'C', 'Ć':'C', 'Š':'S', 'Đ':'Dj', 'Ž':'Z'}
    for k, v in m.items(): txt = txt.replace(k, v)
    return txt

def prikazi_i_zapisti(naslov, poruka, trajanje=150):
    tft.prikazi_poruku(ukloni_kvacice(naslov), ukloni_kvacice(poruka))
    try:
        zujalica.sviraj(trajanje)
    except:
        pass

def azuriraj_meni_i_zapisti(sviraj=True):
    tft.azuriraj_meni(pohrana.podaci, ubaceni_novac, temp=trenutna_temp)
    if sviraj:
        try:
            zujalica.sviraj(100)
        except:
            pass

# MQTT Povratna funkcija
def mqtt_povratna_funkcija(tema, poruka):
    global ubaceni_novac
    print("\n" + "="*40)
    print("[MQTT PRIMLJENA PORUKA]")
    try:
        t = tema.decode('utf-8')
        sirova_poruka = poruka.decode('utf-8').strip()
        print(f"  Tema: {t}")
        print(f"  Poruka: {sirova_poruka}")
        print("="*40 + "\n")
        
        try:
            zujalica.sviraj(100)
        except:
            pass
            
        stavke = []
        
        # A) Obrada na temi automat/komanda (od agenta/glavnog sistema)
        if t == config.MQTT_TOPIC_KOMANDA:
            try:
                m = json.loads(sirova_poruka)
            except ValueError:
                m = json.loads(sirova_poruka.replace("'", '"'))
                
            komanda = m.get("komanda")
            if komanda == "kupi":
                if "proizvodi" in m:
                    for item in m["proizvodi"]:
                        p_ref = item.get("naziv") or item.get("id") or item.get("proizvod")
                        kol = int(item.get("kolicina", 1))
                        if p_ref:
                            stavke.append({"proizvod_ref": p_ref, "kolicina": kol})
                elif "proizvod" in m:
                    p_ref = m.get("proizvod")
                    kol = int(m.get("kolicina", 1))
                    stavke.append({"proizvod_ref": p_ref, "kolicina": kol})
            elif komanda == "stanje":
                mqtt.objavi(config.MQTT_TOPIC_STANJE, dobavi_stanje_rjecnik())
                return
            elif komanda == "tft":
                naslov = m.get("naslov", "Obavjestenje")
                poruka = m.get("poruka", "")
                prikazi_i_zapisti(naslov, poruka, trajanje=300)
                mqtt.objavi(config.MQTT_TOPIC_STATUS, {"status": "uspjeh", "poruka": "Poruka prikazana na TFT"})
                time.sleep(3.0)
                azuriraj_meni_i_zapisti(sviraj=True)
                return
                    
        # B) Obrada na temi automat/kupovina (direktno iz MQTT Dash-a / HiveMQ-a)
        elif t == config.MQTT_TOPIC_KUPOVINA:
            if sirova_poruka.startswith("{") or sirova_poruka.startswith("["):
                try:
                    m = json.loads(sirova_poruka)
                    if isinstance(m, list):
                        for item in m:
                            p_ref = item.get("naziv") or item.get("id") or item.get("proizvod")
                            kol = int(item.get("kolicina", 1))
                            if p_ref:
                                stavke.append({"proizvod_ref": p_ref, "kolicina": kol})
                    elif isinstance(m, dict):
                        if "proizvodi" in m:
                            for item in m["proizvodi"]:
                                p_ref = item.get("naziv") or item.get("id") or item.get("proizvod")
                                kol = int(item.get("kolicina", 1))
                                if p_ref:
                                    stavke.append({"proizvod_ref": p_ref, "kolicina": kol})
                        else:
                            p_ref = m.get("proizvod") or m.get("naziv")
                            kol = int(m.get("kolicina", 1))
                            if p_ref:
                                stavke.append({"proizvod_ref": p_ref, "kolicina": kol})
                except:
                    stavke.append({"proizvod_ref": sirova_poruka, "kolicina": 1})
            else:
                stavke.append({"proizvod_ref": sirova_poruka, "kolicina": 1})
                
        if len(stavke) > 0:
            validne_stavke = []
            for stavka in stavke:
                p_ref = stavka["proizvod_ref"]
                p = pohrana.preuzmi_proizvod(p_ref)
                if not p:
                    prikazi_i_zapisti("Greska", f"Nepoznat proizvod:\n{p_ref}", trajanje=300)
                    mqtt.objavi(config.MQTT_TOPIC_STATUS, {"status": "greska", "poruka": f"Proizvod {p_ref} ne postoji"})
                    time.sleep(2.0)
                    azuriraj_meni_i_zapisti(sviraj=True)
                    return
                stavka["proizvod_obj"] = p
                validne_stavke.append(stavka)
                
            ukupna_cijena = sum(float(s["proizvod_obj"]["cijena"]) * s["kolicina"] for s in validne_stavke)
            
            # 1. Provjera ubačenog novca
            if ubaceni_novac < ukupna_cijena:
                prikazi_i_zapisti("Greska", f"Nema novca!\nPotrebno: {ukupna_cijena:.2f} KM\nUbaceno: {ubaceni_novac:.2f} KM", trajanje=300)
                mqtt.objavi(config.MQTT_TOPIC_STATUS, {"status": "greska", "poruka": f"Nedovoljno novca za narudzbinu (Cijena: {ukupna_cijena:.2f}KM, Ubaceno: {ubaceni_novac:.2f}KM)"})
                time.sleep(2.0)
                azuriraj_meni_i_zapisti(sviraj=True)
                return
                
            # 2. Provjera zaliha
            for s in validne_stavke:
                p = s["proizvod_obj"]
                potrebno = s["kolicina"]
                if p["stanje"] < potrebno:
                    prikazi_i_zapisti("Greska", f"Nema proizvoda!\n{p['naziv']}\nrasprodano", trajanje=300)
                    mqtt.objavi(config.MQTT_TOPIC_STATUS, {"status": "greska", "poruka": f"Nedovoljno zaliha za proizvod {p['naziv']} (Potrebno: {potrebno}, Na stanju: {p['stanje']})"})
                    time.sleep(2.0)
                    azuriraj_meni_i_zapisti(sviraj=True)
                    return
                    
            # 3. Kupovina
            prikazi_i_zapisti("Kupovina...", f"Ubaceno: {ubaceni_novac:.2f} KM", trajanje=200)
            time.sleep(1.5)
            
            # Oduzimamo novac
            ubaceni_novac -= ukupna_cijena
            
            # Procesuiramo svaku stavku
            for s in validne_stavke:
                p = s["proizvod_obj"]
                kolicina = s["kolicina"]
                
                # Smanjujemo zalihe i pravimo transakcije
                for _ in range(kolicina):
                    pohrana.smanji_zalihe(p["id"])
                    pohrana.dodaj_mqtt_transakciju(p["naziv"], p["cijena"])
                
                # Pokrećemo servo motor odgovarajući broj puta
                for _ in range(kolicina):
                    if p["id"] == 1: servo1.izbaci()
                    elif p["id"] == 2: servo2.izbaci()
                    elif p["id"] == 3: servo3.izbaci()
                    elif p["id"] == 4: servo4.izbaci()
                    time.sleep(0.5)
                    
            zujalica.sviraj(500)
            mqtt.objavi(config.MQTT_TOPIC_STATUS, {"status": "uspjeh", "poruka": f"Izbacena narudzbina (Ukupno: {ukupna_cijena:.2f}KM)"})
            
            # Pošalji i novo stanje
            mqtt.objavi(config.MQTT_TOPIC_STANJE, dobavi_stanje_rjecnik())
            
            # Vraćanje kusura (1 KM = puni krug 4. servo motora)
            preostali_kusur = ubaceni_novac
            if preostali_kusur >= 1.00:
                broj_kovanica = int(preostali_kusur)
                prikazi_i_zapisti("Kusur...", f"Vraca se: {broj_kovanica} KM", trajanje=200)
                time.sleep(1.0)
                for _ in range(broj_kovanica):
                    servo4.izbaci()
                    time.sleep(0.5)
            
            # Resetujemo ubačeni novac
            ubaceni_novac = 0.00
            
            # Prikazujemo "Hvala" nakon izbacivanja i kusura
            prikazi_i_zapisti("Hvala", "Hvala na kupovini!", trajanje=200)
            time.sleep(2.0)
            azuriraj_meni_i_zapisti(sviraj=True)
            
    except Exception as e:
        print("Greška u obradi MQTT poruke:", e)

# MQTT Menadžer
mqtt = MqttMenadzer(mqtt_povratna_funkcija)
mqtt.povezi_se()

# Šaljemo inicijalno stanje agentu pri povezivanju
def dobavi_stanje_rjecnik():
    st = {
        "prihod_danas": pohrana.podaci["prihod_danas"],
        "temperatura": trenutna_temp,
        "ubaceni_novac": ubaceni_novac
    }
    for p in pohrana.podaci["proizvodi"]:
        st[p["naziv"]] = p["stanje"]
    return st

if mqtt.povezan:
    mqtt.objavi(config.MQTT_TOPIC_STANJE, dobavi_stanje_rjecnik())

# Inicijalni prikaz
trenutna_temp = dht_senzor.izmjeri()
if trenutna_temp is None:
    trenutna_temp = 24.5
azuriraj_meni_i_zapisti(sviraj=False)

print("========================================")
print(" TESTIRANJE HARDVERA U TOKU...")
print("========================================")

# 1. Test displeja
prikazi_i_zapisti("TEST HARDVERA", "Pokretanje testne sekvence...", trajanje=200)
time.sleep(1.0)

# 2. Test zujalice
print("[TEST] Zujalica...")
zujalica.sviraj(300)
time.sleep(1.0)


# 4. Test motora (DC i Servo)
print("[TEST] Motori (izbacivanje)...")
for i, m_obj in enumerate([servo1, servo2, servo3, servo4]):
    tip = "DC Motor" if i < 3 else "Servo Motor"
    print(f" -> Motor {i+1} ({tip}, Pin: {m_obj.pin_num})")
    m_obj.izbaci()
    time.sleep(0.5)

# 5. Test DHT senzora
print("[TEST] DHT Senzor...")
temp_test = dht_senzor.izmjeri()
print(f" -> Temperatura: {temp_test:.1f} C")
time.sleep(1.0)

# 6. Test ultrazvucnog senzora
print("[TEST] Ultrazvucni senzor...")
dist_test = ultrasonic.izmjeri_udaljenost()
print(f" -> Izmjerena udaljenost: {dist_test:.1f} cm")
time.sleep(1.0)

# 7. Test detektora kovanica (LDR)
print("[TEST] Detektori kovanica (LDR digitalno stanje)...")
ldr1_val = detektor_kovanica.pin1.value()
ldr2_val = detektor_kovanica.pin2.value()
print(f" -> LDR 1KM (Pin {config.LDR_1KM_PIN}): Stanje={ldr1_val} (Kalibrisano svjetlo: {detektor_kovanica.svjetlo1})")
print(f" -> LDR 2KM (Pin {config.LDR_2KM_PIN}): Stanje={ldr2_val} (Kalibrisano svjetlo: {detektor_kovanica.svjetlo2})")
time.sleep(1.0)

print("========================================")
print(" AUTOMAT JE SPREMAN ZA RAD")
print("========================================")

# --- GLAVNA PETLJA ---
zadnji_minut = -1
zadnja_mqtt_provjera = time.ticks_ms()
zadnja_provjera_udaljenosti = time.ticks_ms()
zadnja_dht_provjera = time.ticks_ms()
zadnji_frejm_animacije = time.ticks_ms()
frejm_brojac = 0
korisnik_prisutan = False

while True:
    # Azuriranje vremena svake minute (kako bi se vrijeme gore lijevo osvjezavalo)
    trenutni_minut = time.localtime()[4]
    if trenutni_minut != zadnji_minut:
        zadnji_minut = trenutni_minut
        if korisnik_prisutan:
            azuriraj_meni_i_zapisti(sviraj=False)
        
    # 0. Azuriranje stanja LDR-ova preko ADC-a
    detektor_kovanica.azuriraj()
    
    # 1. Provjera novčića (ocitana stanja)
    if detektor_kovanica.kovanice_1km > 0:
        ubaceni_novac += 1.00
        detektor_kovanica.kovanice_1km -= 1
        zujalica.sviraj(100, frekvencija=1500)
        import time as t_mod
        mqtt.objavi(config.MQTT_TOPIC_NOVCANICE, {"apoen": 1, "timestamp": f"{t_mod.time()}"})
        if korisnik_prisutan:
            azuriraj_meni_i_zapisti(sviraj=False)
        
    if detektor_kovanica.kovanice_2km > 0:
        ubaceni_novac += 2.00
        detektor_kovanica.kovanice_2km -= 1
        zujalica.sviraj(100, frekvencija=2000)
        import time as t_mod
        mqtt.objavi(config.MQTT_TOPIC_NOVCANICE, {"apoen": 2, "timestamp": f"{t_mod.time()}"})
        if korisnik_prisutan:
            azuriraj_meni_i_zapisti(sviraj=False)
        
    # 3. Web server
    web.obradi_zahtjeve()
    
    # 4. MQTT (Provjera i automatski reconnect)
    trenutno_vrijeme = time.ticks_ms()
    if not mqtt.povezan:
        # Ako je veza prekinuta, pokušaj ponovno spajanje svakih 10 sekundi
        if not hasattr(mqtt, 'zadnji_pokusaj_reconnect') or time.ticks_diff(trenutno_vrijeme, mqtt.zadnji_pokusaj_reconnect) > 10000:
            mqtt.zadnji_pokusaj_reconnect = trenutno_vrijeme
            print("[MQTT] Veza sa brokerom prekinuta. Pokusavam ponovno povezivanje...")
            if mqtt.povezi_se():
                print("[MQTT] Uspjesno ponovo povezan sa brokerom!")
                mqtt.objavi(config.MQTT_TOPIC_STANJE, dobavi_stanje_rjecnik())
    else:
        if time.ticks_diff(trenutno_vrijeme, zadnja_mqtt_provjera) > 50:
            mqtt.provjeri_poruke()
            zadnja_mqtt_provjera = trenutno_vrijeme
        
    # 5. Ultrazvucni senzor (provjera svakih 500 ms)
    if time.ticks_diff(trenutno_vrijeme, zadnja_provjera_udaljenosti) > 500:
        udaljenost = ultrasonic.izmjeri_udaljenost()
        if 0.0 < udaljenost < 50.0:
            if not korisnik_prisutan:
                korisnik_prisutan = True
                print("[SENZOR] Korisnik se priblizio!")
                prikazi_i_zapisti("DOBRO DOSLI", "Recite narudzbu\nSkenirajte QR KOD\nza komunikaciju", trajanje=100)
                time.sleep(2.0)
                azuriraj_meni_i_zapisti(sviraj=False)
        else:
            if korisnik_prisutan:
                korisnik_prisutan = False
                print("[SENZOR] Korisnik se udaljio.")
                tft.ocisti()
        zadnja_provjera_udaljenosti = trenutno_vrijeme
        
    # 6. Pokretanje animacije ako korisnik NIJE prisutan (svakih 300 ms)
    if not korisnik_prisutan:
        if time.ticks_diff(trenutno_vrijeme, zadnji_frejm_animacije) > 300:
            tft.prikazi_animaciju(frejm_brojac)
            frejm_brojac += 1
            zadnji_frejm_animacije = trenutno_vrijeme
        
    # 7. DHT Senzor (provjera svake 5 sekunde i ispis u terminal)
    if time.ticks_diff(trenutno_vrijeme, zadnja_dht_provjera) > 5000:
        nova_temp = dht_senzor.izmjeri()
        if nova_temp is None:
            nova_temp = trenutna_temp if trenutna_temp is not None else 24.5
        print(f"[DHT11 SENZOR] Temperatura: {nova_temp:.1f} C")
        if nova_temp != trenutna_temp:
            trenutna_temp = nova_temp
            if korisnik_prisutan:
                azuriraj_meni_i_zapisti(sviraj=False)
        zadnja_dht_provjera = trenutno_vrijeme
        
    time.sleep_ms(10)
