#!/usr/bin/env python3
import json
import time
import threading
import paho.mqtt.client as mqtt
from mcp.server.fastmcp import FastMCP

# ==========================================
#  KONFIGURACIJA MCP SERVERA I MQTT BROKERA
# ==========================================
MQTT_BROKER = "195.130.59.221"
MQTT_PORT = 1883

# Kreiranje FastMCP servera
mcp = FastMCP("Pametni Automat MCP Server")

class MqttBridge:
    def __init__(self):
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        
        self.stanje_data = None
        self.status_data = None
        
        # Eventi za sinhronizaciju (cekamo asinhroni odgovor preko MQTT-a)
        self.stanje_event = threading.Event()
        self.status_event = threading.Event()
        
    def on_connect(self, client, userdata, flags, rc):
        print(f"[MQTT] Povezan sa brokerom (kod={rc})")
        # Pretplaćujemo se na teme sa kojih automat šalje informacije
        self.client.subscribe("automat/stanje")
        self.client.subscribe("automat/status")
        
    def on_message(self, client, userdata, msg):
        topic = msg.topic
        payload = msg.payload.decode('utf-8')
        print(f"[MQTT DUST] Stigla poruka na temu {topic}: {payload}")
        
        try:
            data = json.loads(payload)
        except:
            data = payload
            
        if topic == "automat/stanje":
            self.stanje_data = data
            self.stanje_event.set()
        elif topic == "automat/status":
            self.status_data = data
            self.status_event.set()
            
    def start(self):
        print(f"[MQTT] Povezivanje na broker {MQTT_BROKER}:{MQTT_PORT}...")
        self.client.connect(MQTT_BROKER, MQTT_PORT, 60)
        self.loop_thread = threading.Thread(target=self.client.loop_forever)
        self.loop_thread.daemon = True
        self.loop_thread.start()
        
    def posalji_komandu_i_cekaj_status(self, komanda_dict, timeout=6.0):
        self.status_event.clear()
        self.status_data = None
        
        payload = json.dumps(komanda_dict)
        print(f"[MQTT SEND] Saljem komandu na automat/komanda: {payload}")
        self.client.publish("automat/komanda", payload)
        
        # Cekamo na odgovor sa automata na temi automat/status
        is_set = self.status_event.wait(timeout)
        if is_set:
            return self.status_data
        return {"status": "greska", "poruka": "Uredjaj nije odgovorio na komandu (Timeout)"}
        
    def dobavi_stanje(self, timeout=6.0):
        self.stanje_event.clear()
        self.stanje_data = None
        
        # Saljemo komandu za dobavljanje stanja
        print("[MQTT SEND] Saljem zahtjev za stanje na automat/komanda...")
        self.client.publish("automat/komanda", json.dumps({"komanda": "stanje"}))
        
        # Cekamo na odgovor sa automata na temi automat/stanje
        is_set = self.stanje_event.wait(timeout)
        if is_set:
            return self.stanje_data
        return {"greska": "Uredjaj nije poslao stanje zaliha (Timeout)"}

# Pokretanje MQTT mosta
bridge = MqttBridge()
bridge.start()


# ==========================================
#  DEFINISANJE MCP ALATA (TOOLS) ZA AGENTA
# ==========================================

@mcp.tool()
def dobavi_stanje_automata() -> str:
    """
    Vraca trenutno stanje svih zaliha na automatu (cipiripi cokoladica, dvojni c, proteinska cokoladica),
    trenutnu temperaturu sa DHT11 senzora, iznos ubačenog novca i ukupni današnji prihod.
    Koristite ovaj alat kada korisnik pita 'sta ima na stanju', 'koliko je ubačeno para',
    'kolika je temperatura' ili 'koliki je danasnji prihod'.
    """
    stanje = bridge.dobavi_stanje()
    return json.dumps(stanje, indent=2, ensure_ascii=False)


@mcp.tool()
def kupi_proizvod(naziv_proizvoda: str, kolicina: int = 1) -> str:
    """
    Pokrece kupovinu jednog ili vise komada odredjenog proizvoda na automatu.
    Naziv proizvoda mora biti jedan od:
    - 'cipiripi cokoladica' (cijena: 1.00 KM)
    - 'dvojni c' (cijena: 2.00 KM)
    - 'proteinska cokoladica' (cijena: 3.00 KM)
    
    Korisnik mora prethodno ubaciti dovoljno novca na samom automatu (fizicki ili preko simulacije) 
    kako bi kupovina uspjela. Agent treba provjeriti stanje ubačenog novca prije pokretanja alata.
    """
    # Mala sanitizacija naziva proizvoda (uklanjanje kvacica i malih/velikih slova)
    naziv_clean = naziv_proizvoda.strip().lower()
    
    komanda = {
        "komanda": "kupi",
        "proizvod": naziv_clean,
        "kolicina": kolicina
    }
    odgovor = bridge.posalji_komandu_i_cekaj_status(komanda)
    return json.dumps(odgovor, indent=2, ensure_ascii=False)


@mcp.tool()
def kupi_vise_razlicitih_proizvoda(proizvodi_lista_json: str) -> str:
    """
    Pokreće kupovinu više različitih proizvoda odjednom.
    Parametar 'proizvodi_lista_json' mora biti JSON string u formatu niza objekata.
    Primjer formata: '[{"naziv": "cipiripi cokoladica", "kolicina": 1}, {"naziv": "dvojni c", "kolicina": 2}]'
    """
    try:
        stavke = json.loads(proizvodi_lista_json)
    except Exception as e:
        return json.dumps({"status": "greska", "poruka": f"Nevalidan JSON format: {str(e)}"})
        
    komanda = {
        "komanda": "kupi",
        "proizvodi": stavke
    }
    odgovor = bridge.posalji_komandu_i_cekaj_status(komanda)
    return json.dumps(odgovor, indent=2, ensure_ascii=False)


@mcp.tool()
def prikazi_poruku_na_tft_ekranu(naslov: str, poruka: str) -> str:
    """
    Ispisuje naslov i poruku na fizickom TFT ekranu pametnog automata.
    Ovo se koristi za prikazivanje obavijesti korisniku (npr. kada nedostaje novca za kupovinu,
    kada nema zaliha na stanju ili bilo koje druge vazne obavijesti od strane asistenta).
    Nakon prikaza, oglasit ce se i zvucni signal (buzzer).
    """
    komanda = {
        "komanda": "tft",
        "naslov": naslov,
        "poruka": poruka
    }
    odgovor = bridge.posalji_komandu_i_cekaj_status(komanda)
    return json.dumps(odgovor, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    # Pokrećemo MCP server preko standardnog ulaza/izlaza (stdio)
    # Ovo omogućava Hermes Agentu da direktno pokrene skriptu i komunicira sa njom
    mcp.run(transport="stdio")
