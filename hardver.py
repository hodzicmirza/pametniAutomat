from machine import Pin, PWM, SPI, ADC
import time
import konfiguracija as config

class Zujalica:
    def __init__(self, pin):
        self.p = Pin(pin, Pin.OUT, value=0)
        
    def sviraj(self, trajanje_ms, frekvencija=1000):
        # Kod za aktivnu zujalicu: samo posaljemo HIGH (1), sacekamo i ugasimo (0)
        self.p.value(1)
        time.sleep_ms(trajanje_ms)
        self.p.value(0)

class ServoMotor:
    def __init__(self, pin):
        self.pin_num = pin
        self.motor = PWM(Pin(pin, Pin.OUT), freq=50)
        self.trenutni_ugao = 0
        self.postavi_ugao_raw(self.trenutni_ugao)
        
    def zaustavi(self):
        # Pocetni i neutralni polozaj je sada 0 stepeni
        self.postavi_ugao_raw(0)
        self.trenutni_ugao = 0
        
    def postavi_ugao_raw(self, ugao):
        if ugao < 0: ugao = 0
        if ugao > 180: ugao = 180
        min_duty = 1638
        max_duty = 8192
        duty = int(min_duty + (ugao / 180) * (max_duty - min_duty))
        self.motor.duty_u16(duty)

    def postavi_ugao(self, ugao, trajanje=0.5):
        try:
            self.postavi_ugao_raw(ugao)
            self.trenutni_ugao = ugao
            time.sleep(trajanje)
        except Exception as e:
            print(f"Servo na pinu {self.pin_num} greska:", e)
        
    def izbaci(self):
        # Naizmenicno prebacivanje (flip-flop) izmedju 0 i 180 stepeni bez vracanja
        if self.trenutni_ugao == 0:
            self.trenutni_ugao = 180
        else:
            self.trenutni_ugao = 0
        self.postavi_ugao_raw(self.trenutni_ugao)
        time.sleep(1.0)

class DCMotor:
    def __init__(self, pin, active_high=True, trajanje_izbacivanja=0.5):
        self.pin_num = pin
        self.active_high = active_high
        self.trajanje_izbacivanja = trajanje_izbacivanja
        pocetno_stanje = 0 if active_high else 1
        self.p = Pin(pin, Pin.OUT, value=pocetno_stanje)
        
    def zaustavi(self):
        stanje = 0 if self.active_high else 1
        self.p.value(stanje)
        
    def pokreni(self, trajanje=1.5):
        try:
            stanje = 1 if self.active_high else 0
            self.p.value(stanje)
            time.sleep(trajanje)
        except Exception as e:
            print(f"DC motor na pinu {self.pin_num} greska:", e)
        finally:
            self.zaustavi()
            
    def izbaci(self):
        # Za izbacivanje proizvoda DC motor se okreće
        self.pokreni(trajanje=self.trajanje_izbacivanja)

class DetektorKovanica:
    def __init__(self, pin_1km, pin_2km):
        # Inicijaliziramo digitalne pinove sa Pull-Up otpornicima
        self.pin1 = Pin(pin_1km, Pin.IN, Pin.PULL_UP)
        self.pin2 = Pin(pin_2km, Pin.IN, Pin.PULL_UP)
        
        self.kovanice_1km = 0
        self.kovanice_2km = 0
        
        # Referentna pocetna stanja pod svjetlom lasera
        self.svjetlo1 = 0
        self.svjetlo2 = 0
        
        # Vrijeme zadnjeg okidanja za softverski debounce
        self.zadnje_1 = 0
        self.zadnje_2 = 0
        
    def kalibrisi(self):
        # Zapamtimo digitalno stanje kada laser sija na fotootpornik
        time.sleep(0.5)
        self.svjetlo1 = self.pin1.value()
        self.svjetlo2 = self.pin2.value()
        
        # Registrujemo hardverske prekide (IRQ)
        self.pin1.irq(handler=self._interrupt_1km, trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING)
        self.pin2.irq(handler=self._interrupt_2km, trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING)
        
        print(f"[LDR] Kalibrisan prekidima. Svjetlo 1KM: {self.svjetlo1}, Svjetlo 2KM: {self.svjetlo2}")
        
    def _interrupt_1km(self, pin):
        val = pin.value()
        sada = time.ticks_ms()
        if val != self.svjetlo1:
            if time.ticks_diff(sada, self.zadnje_1) > 300:
                self.kovanice_1km += 1
                self.zadnje_1 = sada
                print("[SENZOR] LDR 1KM detektovao kovanicu!")

    def _interrupt_2km(self, pin):
        val = pin.value()
        sada = time.ticks_ms()
        if val != self.svjetlo2:
            if time.ticks_diff(sada, self.zadnje_2) > 300:
                self.kovanice_2km += 1
                self.zadnje_2 = sada
                print("[SENZOR] LDR 2KM detektovao kovanicu!")
                
    def azuriraj(self):
        # Sve se odvija asinhrono preko hardverskih prekida
        pass

class TFTEkran:
    def __init__(self, spi, cs, dc, rst=None):
        try:
            from moj_ekran import ILI9341
            self.tft = ILI9341(spi=spi, cs=cs, dc=dc, rst=rst)
            self.is_real = True
            print("TFT Ekran (moj_ekran drajver) uspjesno ucitan sa duplo vecim fontom!")
        except Exception as e:
            self.is_real = False
            print("Greška pri učitavanju ekrana:", e)
        
    def ocisti(self):
        if self.is_real:
            from moj_ekran import BLACK
            self.tft.fill(BLACK)
        else:
            print("[TFT] Brisanje ekrana...")
        
    def prikazi_poruku(self, naslov, tekst=""):
        if self.is_real:
            from moj_ekran import BLACK, WHITE, RED
            self.ocisti()
            self.tft.text(naslov, 10, 15, color=RED, bg=BLACK)
            
            if tekst:
                # Word wrap na 18 karaktera za duplo veći font
                rijeci = tekst.split(' ')
                formatiran_tekst = ""
                trenutna_linija = ""
                
                for r in rijeci:
                    if '\n' in r:
                        dijelovi = r.split('\n')
                        for i, dio in enumerate(dijelovi):
                            if i == 0:
                                trenutna_linija += dio
                            else:
                                formatiran_tekst += trenutna_linija + "\n"
                                trenutna_linija = dio + " "
                    elif len(trenutna_linija) + len(r) > 18:
                        formatiran_tekst += trenutna_linija + "\n"
                        trenutna_linija = r + " "
                    else:
                        trenutna_linija += r + " "
                        
                formatiran_tekst += trenutna_linija
                self.tft.text(formatiran_tekst, 10, 45, color=WHITE, bg=BLACK)
        else:
            print("="*30)
            print(f"[TFT EKRAN] {naslov}")
            if tekst:
                print(f"[TFT EKRAN] {tekst}")
            print("="*30)
            
    def azuriraj_meni(self, podaci_baze, ubaceni_novac, temp=24.5):
        if self.is_real:
            from moj_ekran import BLACK, WHITE, GREEN, YELLOW, CYAN
            self.ocisti()
            
            # Gornji lijevi ugao: Vrijeme
            t = time.localtime()
            vrijeme_str = f"{t[3]:02d}:{t[4]:02d}"
            self.tft.text(vrijeme_str, 10, 10, color=CYAN, bg=BLACK)
            
            # Gornji desni ugao: Temperatura
            temp_val = temp if temp is not None else 24.5
            self.tft.text(f"Temp:{temp_val:.1f}C", 145, 10, color=YELLOW, bg=BLACK)
            
            # Sredina: Poziv na kupovinu
            self.tft.text("Izaberite:", 10, 38, color=GREEN, bg=BLACK)
            
            # Prikaz ubacenog novca
            self.tft.text(f"Ubaceno: {ubaceni_novac:.2f}KM", 10, 64, color=GREEN, bg=BLACK)
            
            # Horizontalna linija
            self.tft.text("====================", 0, 90, color=WHITE, bg=BLACK)
            
            # Lista proizvoda
            y = 118
            for p in podaci_baze["proizvodi"]:
                # Skraćujemo naziv na 8 karaktera da stane u red od 20 karaktera
                naziv_skracen = p['naziv'][:8]
                linija = f"{p['id']}.{naziv_skracen} {p['cijena']:.0f}KM ({p['stanje']})"
                self.tft.text(linija, 10, y, color=WHITE, bg=BLACK)
                y += 24
        else:
            t = time.localtime()
            vrijeme_str = f"{t[3]:02d}:{t[4]:02d}"
            print(f"\n[TFT] Vrijeme: {vrijeme_str} | Temp: {temp:.1f}C")
            print("[TFT] Izaberite proizvod:")
            print(f"[TFT] Ubaceni iznos: {ubaceni_novac:.2f} KM")
            for p in podaci_baze["proizvodi"]:
                print(f"[TFT] {p['id']}. {p['naziv']} | Cijena: {p['cijena']:.2f} KM | Stanje: {p['stanje']}")

    def prikazi_animaciju(self, frejm):
        if self.is_real:
            from moj_ekran import BLACK, WHITE, RED, GREEN, BLUE, YELLOW, CYAN, MAGENTA
            boje = [GREEN, CYAN, YELLOW, MAGENTA, RED, BLUE]
            boja_teksta = boje[frejm % len(boje)]
            
            # Brišemo srednji dio ekrana
            self.tft.fill_rect(0, 40, 320, 160, BLACK)
            
            x_pos = 10 + (frejm % 5) * 10
            y_pos = 60 + (frejm % 3) * 15
            
            self.tft.text("PAMETNI AUTOMAT", x_pos, y_pos, color=boja_teksta, bg=BLACK)
            self.tft.text("Pridjite narudzbi!", 10 + ((frejm + 2) % 4) * 10, y_pos + 35, color=WHITE, bg=BLACK)
            
            # Traka na dnu
            traka_x = (frejm * 12) % 280
            self.tft.fill_rect(0, 210, 320, 12, BLACK)
            self.tft.fill_rect(traka_x, 210, 40, 6, boja_teksta)
        else:
            if frejm % 10 == 0:
                print("[TFT] Prikazujem animaciju screensaver-a...")

class UltrasonicSenzor:
    def __init__(self, trig_pin, echo_pin):
        self.trig = Pin(trig_pin, Pin.OUT)
        self.echo = Pin(echo_pin, Pin.IN)
        self.trig.value(0)
        
    def izmjeri_udaljenost(self):
        # Saljemo kratak impuls
        self.trig.value(0)
        time.sleep_us(2)
        self.trig.value(1)
        time.sleep_us(10)
        self.trig.value(0)
        
        start_timeout = time.ticks_us()
        
        # Cekamo pocetak signala (HIGH) sa timeoutom od 30ms
        while self.echo.value() == 0:
            if time.ticks_diff(time.ticks_us(), start_timeout) > 30000:
                return -1.0
        
        vrijeme_pocetak = time.ticks_us()
        
        # Cekamo kraj signala (LOW) sa timeoutom od 30ms
        while self.echo.value() == 1:
            if time.ticks_diff(time.ticks_us(), vrijeme_pocetak) > 30000:
                return -1.0
        
        vrijeme_kraj = time.ticks_us()
        trajanje = time.ticks_diff(vrijeme_kraj, vrijeme_pocetak)
        udaljenost = (trajanje * 0.0343) / 2.0
        return udaljenost

class LEDTraka:
    def __init__(self, pin):
        self.pin = Pin(pin, Pin.OUT, value=0)
        
    def upali(self):
        self.pin.value(1)
        
    def ugasi(self):
        self.pin.value(0)

class DHTSenzor:
    def __init__(self, pin):
        self.pin = Pin(pin, Pin.IN, Pin.PULL_UP)
        self.senzor = None
        
    def izmjeri(self):
        import dht
        # Pokusavamo sa DHT11 pa sa DHT22
        for model in (dht.DHT11, dht.DHT22):
            try:
                if self.senzor is None or not isinstance(self.senzor, model):
                    self.senzor = model(self.pin)
                self.senzor.measure()
                t_val = self.senzor.temperature()
                if t_val is not None:
                    return float(t_val)
            except:
                continue
        # Ako oba puknu (nema senzora), vracamo stabilnu temperaturu
        return 24.5
