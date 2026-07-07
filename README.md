# Pametni automat za prodaju (IoT)

Ovaj repozitorij sadrži izvorni kod za **Pametni automat za prodaju** razvijen za ESP32 mikrokontroler koristeći MicroPython. Projekat integriše rad sa senzorima, motorima, TFT ekranom, MQTT komunikacijom i lokalnim web serverom kako bi stvorio potpuno funkcionalan, pametan i povezan sistem prodaje.

## Članovi tima
* **Mirza Hodžić, Emina Vatrić, Ajša Brka, Irhad Breščić**
* *(Dodajte ostale članove tima ukoliko ih ima)*

## Dokumentacija i Linkovi

* **[Korisničko uputstvo (PDF)](https://files.hodzicmirza.com/Pametni_automat_za_prodaju_korisnicko_uputstvo.pdf)**  
  Detaljno uputstvo o korištenju i rukovanju automatom iz perspektive krajnjeg korisnika i administratora.
  
* **[Dokumentacija realizacije (PDF)](https://files.hodzicmirza.com/Pametni_automat_za_prodaju_dokumentacija_realizacije.pdf)**  
  Tehnička dokumentacija, šeme povezivanja hardvera i arhitektura sistema.

* **[Video Demo (YouTube)](https://www.youtube.com/watch?v=-SOqfkU1b-I)**  
  Praktični prikaz rada automata, detekcije kovanica i izbacivanja proizvoda.

## Struktura projekta

- `main.py` - Glavna ulazna tačka projekta; inicijalizacija i glavna petlja sistema.
- `hardver.py` - Klasna realizacija hardverskih komponenti (DC motori, servo motori, zujalica, detektori i ultrazvuk).
- `moj_ekran.py` - Biblioteke i UI/UX rješenja za prikaz korisničkog interfejsa na TFT ekranu (meniji, animacije).
- `konfiguracija.py` - Definicija svih pinova i osnovnih postavki sistema.
- `pohrana.py` & `sdcard.py` - Upravljanje SD karticom i lokalnom JSON bazom sa stanjem zaliha i cijenama.
- `mqtt_klijent.py` - MQTT menadžer za dvosmjernu komunikaciju i sinhronizaciju (uključujući podršku za *Hermes Agent*).
- `mreza.py` & `/web` - Lokalni web server, API rute, Access Point mod i statički fajlovi (HTML/CSS/JS) za dashboard.

## Pokretanje

1. Konfigurišite svoje MQTT i Wi-Fi postavke u `konfiguracija.py`.
2. Prebacite sve `.py` datoteke i direktorij `/web` na internu memoriju ESP32 uređaja (ili SD karticu).
3. Resetujte mikrokontroler; uređaj će se inicijalizovati i započeti rad u `main.py`.
