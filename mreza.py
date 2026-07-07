import network
import socket
import konfiguracija as config
import json

class WebSistem:
    def __init__(self, pohrana, refill_callback=None):
        self.pohrana = pohrana
        self.refill_callback = refill_callback
        self.ap = network.WLAN(network.AP_IF)
        self.soket = None
        
    def pokreni_ap(self):
        self.ap.active(True)
        self.ap.config(essid=config.AP_SSID, password=config.AP_PASS, authmode=network.AUTH_WPA_WPA2_PSK)
        print("WiFi AP Aktivan. IP:", self.ap.ifconfig()[0])
        
    def povezi_na_wifi(self):
        import time
        self.sta = network.WLAN(network.STA_IF)
        try:
            self.sta.active(True)
        except OSError:
            pass # Ignorisanje greške aktivacije
            
        time.sleep(1) # Neophodno vrijeme da se adapter stabilizuje
        
        try:
            self.sta.disconnect() # Čisti prethodna stanja koja mogu uzrokovati 'Internal State Error'
        except Exception:
            pass
            
        try:
            self.sta.connect(config.WIFI_SSID, config.WIFI_PASS)
        except OSError as e:
            print("Nastala je greška pri connect, pokušavamo zaobići:", e)
        print(f"Povezivanje na {config.WIFI_SSID}...")
        for _ in range(15):
            if self.sta.isconnected():
                print("Spojen na kucni WiFi! IP:", self.sta.ifconfig()[0])
                return True
            time.sleep(1)
            
        print("Neuspješno spajanje na WiFi.")
        return False
        
    def pokreni_server(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        except Exception:
            pass
        s.bind(('', 80))
        s.listen(5)
        s.setblocking(False)
        self.soket = s
        print("Web server pokrenut na portu 80")

    def obradi_zahtjeve(self):
        if not self.soket:
            return
            
        try:
            konekcija, adresa = self.soket.accept()
            zahtjev = konekcija.recv(1024).decode('utf-8')
            if not zahtjev:
                konekcija.close()
                return
                
            linije = zahtjev.split('\r\n')
            prva_linija = linije[0].split(' ')
            putanja = '/'
            if len(prva_linija) > 1:
                putanja = prva_linija[1]

            if putanja == '/api/stanje':
                # Vrati JSON API
                podaci = json.dumps(self.pohrana.podaci)
                odgovor = f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nAccess-Control-Allow-Origin: *\r\n\r\n{podaci}"
                konekcija.send(odgovor.encode('utf-8'))
            elif putanja == '/api/refill':
                # Dopuni sve proizvode na njihova maksimalna stanja (5, 5, 3)
                self.pohrana.refill_sve()
                
                # Vrati JSON odgovor o uspjehu
                odgovor = "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nAccess-Control-Allow-Origin: *\r\n\r\n{\"status\":\"success\",\"message\":\"Zalihe su dopunjene!\"}"
                konekcija.send(odgovor.encode('utf-8'))
                
                # Pozovi callback za osvježavanje TFT ekrana ako je definisan
                if self.refill_callback:
                    try:
                        self.refill_callback()
                    except Exception as e:
                        print("Greska u refill callback-u:", e)
            elif putanja == '/api/proizvodi/dopuni':
                # Pojedinačna dopuna proizvoda (čitanje JSON body-ja iz POST zahtjeva)
                try:
                    delovi = zahtjev.split('\r\n\r\n')
                    if len(delovi) > 1:
                        telo = delovi[1].strip()
                        if telo:
                            podaci_post = json.loads(telo)
                            p_id = podaci_post.get("id")
                            if p_id is not None:
                                self.pohrana.refill_proizvod(p_id)
                except Exception as e:
                    print("Greska pri obradi pojedinacnog refill-a:", e)
                    
                odgovor = "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nAccess-Control-Allow-Origin: *\r\n\r\n{\"status\":\"success\",\"message\":\"Proizvod dopunjen!\"}"
                konekcija.send(odgovor.encode('utf-8'))
                
                if self.refill_callback:
                    try:
                        self.refill_callback()
                    except Exception as e:
                        print("Greska u refill callback-u:", e)
            else:
                # Serviraj statičke fajlove isključivo sa interne memorije ESP32
                if putanja == '/': putanja = '/index.html'
                fizicka_putanja = f"web{putanja}"
                
                # Odredi Content-Type
                ctype = "text/html"
                if putanja.endswith(".css"): ctype = "text/css"
                elif putanja.endswith(".js"): ctype = "application/javascript"
                
                try:
                    with open(fizicka_putanja, 'r') as f:
                        sadrzaj = f.read()
                    odgovor = f"HTTP/1.1 200 OK\r\nContent-Type: {ctype}\r\n\r\n{sadrzaj}"
                    konekcija.send(odgovor.encode('utf-8'))
                except Exception:
                    odgovor = "HTTP/1.1 404 Not Found\r\n\r\n404 Fajl nije pronadjen"
                    konekcija.send(odgovor.encode('utf-8'))
                    
            konekcija.close()
        except OSError:
            pass # Nema konekcije, ne blokiraj
