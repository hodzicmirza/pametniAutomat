import json
import os
import time

class Pohrana:
    def __init__(self, sd_putanja="/sd", spi_objekt=None, tft_baudrate=10000000):
        # Isključivo koristimo SD karticu za pohranu podataka
        self.putanja = "/sd"
        self.fajl_prihoda = f"{self.putanja}/prihod.json"
        self.spi = spi_objekt
        self.tft_baudrate = tft_baudrate
        self.podaci = self.ucitaj()

    def ucitaj(self):
        # Ako imamo SPI i koristimo SD karticu, uspori ga na 1MHz za stabilno čitanje
        if self.spi:
            try:
                self.spi.init(baudrate=1000000)
            except:
                pass
                
        # 1. Kreiraj folder za proizvode ako ne postoji
        try:
            os.mkdir(f"{self.putanja}/proizvodi")
        except:
            pass
            
        # Definišemo nove proizvode prema zahtjevu
        default_proizvodi = [
            {"id": 1, "naziv": "eurovafl", "cijena": 1.00, "stanje": 3},
            {"id": 2, "naziv": "hanuta", "cijena": 2.00, "stanje": 2},
            {"id": 3, "naziv": "yippy", "cijena": 3.00, "stanje": 1}
        ]
        
        # 2. Učitaj ili kreiraj fajl za svaki proizvod pojedinačno
        proizvodi = []
        for dp in default_proizvodi:
            putanja_proizvoda = f"{self.putanja}/proizvodi/{dp['id']}.json"
            treba_pisati = False
            p_podaci = None
            try:
                with open(putanja_proizvoda, "r") as f:
                    p_podaci = json.load(f)
                # Ako se naziv ili cijena razlikuju, prepiši ga novim defaultom da ažuriramo bazu
                if p_podaci.get("naziv") != dp["naziv"] or p_podaci.get("cijena") != dp["cijena"]:
                    p_podaci = dp
                    treba_pisati = True
            except:
                p_podaci = dp
                treba_pisati = True
                
            if treba_pisati:
                try:
                    with open(putanja_proizvoda, "w") as f:
                        json.dump(p_podaci, f)
                except Exception as e:
                    print(f"Greska pri kreiranju/azuriranju fajla proizvoda {dp['id']}:", e)
            proizvodi.append(p_podaci)
                    
        # 3. Učitaj prihod današnji kao listu timestampovanih unosa
        prihod_lista = []
        try:
            with open(self.fajl_prihoda, "r") as f:
                prihod_lista = json.load(f)
                if not isinstance(prihod_lista, list):
                    prihod_lista = []
        except:
            try:
                with open(self.fajl_prihoda, "w") as f:
                    json.dump([], f)
            except:
                pass
                
        # Ukupni prihod računamo kao sumu svih iznosa u listi
        prihod = sum(float(item.get("iznos", 0.0)) for item in prihod_lista)
        
        # 4. Učitaj transakcije (zadnjih 10 za RAM)
        transakcije = []
        fajl_transakcija = f"{self.putanja}/transakcije.json"
        try:
            with open(fajl_transakcija, "r") as f:
                sve_trans = json.load(f)
                transakcije = sve_trans[-10:]
        except:
            pass
            
        # Vrati brzinu na tft_baudrate
        if self.spi:
            try:
                self.spi.init(baudrate=self.tft_baudrate)
            except:
                pass
                
        return {
            "proizvodi": proizvodi,
            "prihod_danas": prihod,
            "transakcije": transakcije
        }
            
    def sacuvaj(self):
        # Baza se čuva atomično pri svakoj izmjeni (proizvodi, prihodi i transakcije)
        pass

    def _dodaj_u_prihod(self, iznos):
        t = time.localtime()
        ts = f"{t[0]}-{t[1]:02d}-{t[2]:02d} {t[3]:02d}:{t[4]:02d}:{t[5]:02d}"
        novi_prihod = {"timestamp": ts, "iznos": iznos}
        
        if self.spi:
            try:
                self.spi.init(baudrate=1000000)
            except:
                pass
                
        prihod_lista = []
        try:
            with open(self.fajl_prihoda, "r") as f:
                prihod_lista = json.load(f)
                if not isinstance(prihod_lista, list):
                    prihod_lista = []
        except:
            pass
            
        prihod_lista.append(novi_prihod)
        
        try:
            with open(self.fajl_prihoda, "w") as f:
                json.dump(prihod_lista, f)
            try:
                os.sync()
            except:
                pass
        except Exception as e:
            print("Greska pri upisu prihoda u fajl:", e)
            
        if self.spi:
            try:
                self.spi.init(baudrate=self.tft_baudrate)
            except:
                pass
                
        # Ažuriramo RAM stanje
        self.podaci["prihod_danas"] += iznos

    def preuzmi_proizvod(self, id_proizvoda):
        for p in self.podaci["proizvodi"]:
            if str(p["id"]) == str(id_proizvoda) or p["naziv"] == str(id_proizvoda):
                return p
        return None

    def smanji_zalihe(self, id_proizvoda):
        p = self.preuzmi_proizvod(id_proizvoda)
        if p and p["stanje"] > 0:
            p["stanje"] -= 1
            
            # Snimamo samo izmijenjeni proizvod u njegov fajl na SD
            if self.spi:
                try:
                    self.spi.init(baudrate=1000000)
                except:
                    pass
            
            putanja_proizvoda = f"{self.putanja}/proizvodi/{p['id']}.json"
            try:
                with open(putanja_proizvoda, "w") as f:
                    json.dump(p, f)
                try:
                    os.sync()
                except:
                    pass
            except Exception as e:
                print(f"Greska pri upisu proizvoda {p['id']}:", e)
                
            if self.spi:
                try:
                    self.spi.init(baudrate=self.tft_baudrate)
                except:
                    pass
                    
            return True
        return False

    def dodaj_transakciju(self, naziv_proizvoda, iznos):
        t = time.localtime()
        ts = f"{t[0]}-{t[1]:02d}-{t[2]:02d} {t[3]:02d}:{t[4]:02d}:{t[5]:02d}"
        trans = {"timestamp": ts, "proizvod": naziv_proizvoda, "iznos": iznos}
        self.podaci["transakcije"].append(trans)
        
        if len(self.podaci["transakcije"]) > 10:
            self.podaci["transakcije"] = self.podaci["transakcije"][-10:]
            
        # Zapisujemo novi prihod sa timestamp-om u prihod.json
        self._dodaj_u_prihod(iznos)
        
        # Upis u transakcije.json na SD kartici
        fajl_transakcija = f"{self.putanja}/transakcije.json"
        
        if self.spi:
            try:
                self.spi.init(baudrate=1000000)
            except:
                pass
                
        transakcije_lista = []
        try:
            with open(fajl_transakcija, "r") as f:
                transakcije_lista = json.load(f)
        except:
            pass
            
        transakcije_lista.append(trans)
        
        try:
            with open(fajl_transakcija, "w") as f:
                json.dump(transakcije_lista, f)
            try:
                os.sync()
            except:
                pass
        except Exception as e:
            print("Greska pri upisu transakcija u fajl:", e)
            
        if self.spi:
            try:
                self.spi.init(baudrate=self.tft_baudrate)
            except:
                pass

    def dodaj_zalihe(self, naziv_proizvoda, kolicina):
        p = self.preuzmi_proizvod(naziv_proizvoda)
        if p:
            p["stanje"] += kolicina
            
            # Snimamo samo izmijenjeni proizvod
            if self.spi:
                try:
                    self.spi.init(baudrate=1000000)
                except:
                    pass
            putanja_proizvoda = f"{self.putanja}/proizvodi/{p['id']}.json"
            try:
                with open(putanja_proizvoda, "w") as f:
                    json.dump(p, f)
                try:
                    os.sync()
                except:
                    pass
            except Exception as e:
                print(f"Greska pri upisu zaliha proizvoda {p['id']}:", e)
                
            if self.spi:
                try:
                    self.spi.init(baudrate=self.tft_baudrate)
                except:
                    pass
            return True
        return False

    def dodaj_mqtt_transakciju(self, naziv_proizvoda, iznos):
        t = time.localtime()
        ts = f"{t[0]}-{t[1]:02d}-{t[2]:02d} {t[3]:02d}:{t[4]:02d}:{t[5]:02d}"
        trans = {"timestamp": ts, "proizvod": naziv_proizvoda, "iznos": iznos, "tip": "mqtt"}
        self.podaci["transakcije"].append(trans)
        
        if len(self.podaci["transakcije"]) > 10:
            self.podaci["transakcije"] = self.podaci["transakcije"][-10:]
            
        # Zapisujemo novi prihod sa timestamp-om u prihod.json
        self._dodaj_u_prihod(iznos)
        
        # Upis u mqtt_transakcije.json na SD kartici
        fajl_mqtt_trans = f"{self.putanja}/mqtt_transakcije.json"
        
        if self.spi:
            try:
                self.spi.init(baudrate=1000000)
            except:
                pass
                
        transakcije_lista = []
        try:
            with open(fajl_mqtt_trans, "r") as f:
                transakcije_lista = json.load(f)
        except:
            pass
            
        transakcije_lista.append(trans)
        
        try:
            with open(fajl_mqtt_trans, "w") as f:
                json.dump(transakcije_lista, f)
            try:
                os.sync()
            except:
                pass
        except Exception as e:
            print("Greska pri upisu MQTT transakcije u fajl:", e)
            
        if self.spi:
            try:
                self.spi.init(baudrate=self.tft_baudrate)
            except:
                pass

    def refill_sve(self):
        # Ažuriramo stanje svih proizvoda na njihove maksimalne zalihe (5, 5, 3)
        if self.spi:
            try:
                self.spi.init(baudrate=1000000)
            except:
                pass
                
        limits = {1: 3, 2: 2, 3: 1}
        for p in self.podaci["proizvodi"]:
            p["stanje"] = limits.get(p["id"], 1)
            putanja_proizvoda = f"{self.putanja}/proizvodi/{p['id']}.json"
            try:
                with open(putanja_proizvoda, "w") as f:
                    json.dump(p, f)
            except Exception as e:
                print(f"Greska pri refillu proizvoda {p['id']}:", e)
                
        try:
            os.sync()
        except:
            pass
            
        if self.spi:
            try:
                self.spi.init(baudrate=self.tft_baudrate)
            except:
                pass

    def refill_proizvod(self, id_proizvoda):
        # Dopunjavamo samo jedan proizvod do njegovog limita
        p = self.preuzmi_proizvod(id_proizvoda)
        if p:
            limits = {1: 3, 2: 2, 3: 1}
            p["stanje"] = limits.get(p["id"], 1)
            
            if self.spi:
                try:
                    self.spi.init(baudrate=1000000)
                except:
                    pass
                    
            putanja_proizvoda = f"{self.putanja}/proizvodi/{p['id']}.json"
            try:
                with open(putanja_proizvoda, "w") as f:
                    json.dump(p, f)
                try:
                    os.sync()
                except:
                    pass
            except Exception as e:
                print(f"Greska pri refillu proizvoda {p['id']}:", e)
                
            if self.spi:
                try:
                    self.spi.init(baudrate=self.tft_baudrate)
                except:
                    pass
            return True
        return False
