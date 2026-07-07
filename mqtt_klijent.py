import json
import konfiguracija as config
try:
    from umqtt.simple import MQTTClient
except ImportError:
    print("umqtt.simple modul nedostaje. Mock MQTT klijenta će biti korišten.")
    class MQTTClient:
        def __init__(self, *args, **kwargs): pass
        def set_callback(self, cb): pass
        def connect(self): pass
        def subscribe(self, topic): pass
        def publish(self, topic, msg): pass
        def check_msg(self): pass

class MqttMenadzer:
    def __init__(self, povratna_funkcija):
        self.klijent = MQTTClient(config.MQTT_CLIENT_ID, config.MQTT_BROKER, port=config.MQTT_PORT, keepalive=60)
        self.klijent.set_callback(povratna_funkcija)
        self.povezan = False
        
    def povezi_se(self):
        try:
            self.klijent.connect()
            self.klijent.subscribe(config.MQTT_TOPIC_KOMANDA.encode('utf-8'))
            self.klijent.subscribe(config.MQTT_TOPIC_KUPOVINA.encode('utf-8'))
            self.povezan = True
            print(f"MQTT Povezan i pretplaćen na:\n  - {config.MQTT_TOPIC_KOMANDA}\n  - {config.MQTT_TOPIC_KUPOVINA}")
            return True
        except Exception as e:
            print("MQTT Greška pri povezivanju:", e)
            self.povezan = False
            return False
            
    def provjeri_poruke(self):
        if self.povezan:
            try:
                self.klijent.check_msg()
            except Exception as e:
                print("MQTT Greška pri čitanju:", e)
                self.povezan = False
                
    def objavi(self, tema, podaci_rjecnik):
        if self.povezan:
            try:
                payload = json.dumps(podaci_rjecnik)
                self.klijent.publish(tema.encode('utf-8'), payload.encode('utf-8'))
            except Exception as e:
                print("MQTT Greška pri slanju:", e)
                self.povezan = False
