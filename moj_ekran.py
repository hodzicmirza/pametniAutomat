from machine import Pin, SPI
import time
import framebuf

# -----------------------------
# RGB565 boje
# -----------------------------
BLACK   = 0x0000
WHITE   = 0xFFFF
RED     = 0xF800
GREEN   = 0x07E0
BLUE    = 0x001F
YELLOW  = 0xFFE0
CYAN    = 0x07FF
MAGENTA = 0xF81F


class ILI9341:
    def __init__(self, spi, cs, dc, rst, width=320, height=240):
        self.spi = spi
        self.cs = Pin(cs, Pin.OUT, value=1)
        self.dc = Pin(dc, Pin.OUT, value=0)
        self.rst = Pin(rst, Pin.OUT, value=1)
        self.width = width
        self.height = height

        self.reset()
        self.init_display()

    def reset(self):
        self.rst.value(1)
        time.sleep_ms(50)
        self.rst.value(0)
        time.sleep_ms(50)
        self.rst.value(1)
        time.sleep_ms(150)

    def write_cmd(self, cmd):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytearray([cmd]))
        self.cs.value(1)

    def write_data(self, data):
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(data)
        self.cs.value(1)

    def init_display(self):
        self.write_cmd(0x01)  # Software reset
        time.sleep_ms(150)

        self.write_cmd(0x28)  # Display OFF

        self.write_cmd(0xCF)
        self.write_data(bytearray([0x00, 0xC1, 0x30]))

        self.write_cmd(0xED)
        self.write_data(bytearray([0x64, 0x03, 0x12, 0x81]))

        self.write_cmd(0xE8)
        self.write_data(bytearray([0x85, 0x00, 0x78]))

        self.write_cmd(0xCB)
        self.write_data(bytearray([0x39, 0x2C, 0x00, 0x34, 0x02]))

        self.write_cmd(0xF7)
        self.write_data(bytearray([0x20]))

        self.write_cmd(0xEA)
        self.write_data(bytearray([0x00, 0x00]))

        self.write_cmd(0xC0)  # Power control
        self.write_data(bytearray([0x23]))

        self.write_cmd(0xC1)  # Power control
        self.write_data(bytearray([0x10]))

        self.write_cmd(0xC5)  # VCOM control
        self.write_data(bytearray([0x3e, 0x28]))

        self.write_cmd(0xC7)
        self.write_data(bytearray([0x86]))

        self.write_cmd(0x36)  # Memory Access Control (Rotacija)
        self.write_data(bytearray([0xE8]))  # 0xE8 za Obrnuti Landscape

        self.write_cmd(0x3A)  # Pixel format
        self.write_data(bytearray([0x55]))  # 16-bit RGB565

        self.write_cmd(0xB1)
        self.write_data(bytearray([0x00, 0x18]))

        self.write_cmd(0xB6)
        self.write_data(bytearray([0x08, 0x82, 0x27]))

        self.write_cmd(0x11)  # Sleep OUT
        time.sleep_ms(120)

        self.write_cmd(0x29)  # Display ON
        time.sleep_ms(20)

    def set_window(self, x0, y0, x1, y1):
        self.write_cmd(0x2A)
        self.write_data(bytearray([
            x0 >> 8, x0 & 0xFF,
            x1 >> 8, x1 & 0xFF
        ]))

        self.write_cmd(0x2B)
        self.write_data(bytearray([
            y0 >> 8, y0 & 0xFF,
            y1 >> 8, y1 & 0xFF
        ]))

        self.write_cmd(0x2C)

    def fill(self, color):
        hi = color >> 8
        lo = color & 0xFF
        
        line = bytearray([hi, lo] * self.width)
        chunk = bytearray(self.width * 2 * 16)
        for i in range(16):
            chunk[i * self.width * 2 : (i + 1) * self.width * 2] = line

        self.set_window(0, 0, self.width - 1, self.height - 1)
        self.cs.value(0)
        self.dc.value(1)
        for _ in range(self.height // 16):
            self.spi.write(chunk)
        self.cs.value(1)

    def fill_rect(self, x, y, w, h, color):
        self.set_window(x, y, x + w - 1, y + h - 1)

        hi = color >> 8
        lo = color & 0xFF
        data = bytearray([hi, lo] * w)

        self.cs.value(0)
        self.dc.value(1)
        for _ in range(h):
            self.spi.write(data)
        self.cs.value(1)

    def text(self, text, x, y, color=WHITE, bg=BLACK):
        """Ispis teksta sa duplo većim fontom (16x16 piksela) bez MemoryError-a"""
        lines = str(text).split('\n')
        trenutni_y = y
        
        for line in lines:
            if not line:
                trenutni_y += 18 # Skok za prazan red (16px + 2px razmak)
                continue
                
            w_normal = len(line) * 8
            h_normal = 8
            
            # 1. Kreiramo standardni RGB565 frame buffer za jednu liniju
            buf = bytearray(w_normal * h_normal * 2)
            fb = framebuf.FrameBuffer(buf, w_normal, h_normal, framebuf.RGB565)
            fb.fill(bg)
            fb.text(line, 0, 0, color)
            
            # 2. Skaliranje u letu na duplo veću širinu i visinu
            w_scaled = w_normal * 2
            h_scaled = h_normal * 2 # 16 piksela
            
            self.set_window(x, trenutni_y, x + w_scaled - 1, trenutni_y + h_scaled - 1)
            
            self.cs.value(0)
            self.dc.value(1)
            
            # Privremeni buffer za skalirani red (širina w_scaled * 2 bajta)
            scaled_row = bytearray(w_scaled * 2)
            
            for row in range(h_normal):
                start = row * w_normal * 2
                for p in range(w_normal):
                    b1 = buf[start + p*2]
                    b2 = buf[start + p*2 + 1]
                    # Dupliramo piksel horizontalno
                    idx = p * 4
                    scaled_row[idx] = b1
                    scaled_row[idx+1] = b2
                    scaled_row[idx+2] = b1
                    scaled_row[idx+3] = b2
                
                # Dupliramo red vertikalno tako što ga šaljemo dva puta
                self.spi.write(scaled_row)
                self.spi.write(scaled_row)
                
            self.cs.value(1)
            
            # Skok na sljedeći red
            trenutni_y += h_scaled + 4 # 16px + 4px razmaka za bolju preglednost


# ============================================
# TFT EKRAN KLASA
# ============================================
class TFTEkran:
    def __init__(self, spi, cs, dc, rst=None):
        try:
            self.tft = ILI9341(spi=spi, cs=cs, dc=dc, rst=rst)
            self.is_real = True
            print("TFT Ekran (moj_ekran drajver) uspjesno ucitan sa duplo vecim fontom!")
        except Exception as e:
            self.is_real = False
            print("Greška pri učitavanju ekrana:", e)
        
    def ocisti(self):
        if self.is_real:
            self.tft.fill(BLACK)
        else:
            print("[TFT] Brisanje ekrana...")
        
    def prikazi_poruku(self, naslov, tekst=""):
        if self.is_real:
            self.ocisti()
            self.tft.text(naslov, 10, 15, RED, BLACK)
            
            if tekst:
                # Word wrap na 18 karaktera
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
                self.tft.text(formatiran_tekst, 10, 45, WHITE, BLACK)
        else:
            print("="*30)
            print(f"[TFT EKRAN] {naslov}")
            if tekst:
                print(f"[TFT EKRAN] {tekst}")
            print("="*30)
            
    def azuriraj_meni(self, podaci_baze, ubaceni_novac, temp=24.5):
        if self.is_real:
            self.ocisti()
            
            # Gornji lijevi ugao: Vrijeme
            t = time.localtime()
            vrijeme_str = f"{t[3]:02d}:{t[4]:02d}"
            self.tft.text(vrijeme_str, 10, 10, CYAN, BLACK)
            
            # Gornji desni ugao: Temperatura
            temp_val = temp if temp is not None else 24.5
            self.tft.text(f"Temp:{temp_val:.1f}C", 180, 10, YELLOW, BLACK)
            
            # Sredina: Poziv na kupovinu
            self.tft.text("Izaberite:", 10, 38, GREEN, BLACK)
            
            # Prikaz ubacenog novca
            self.tft.text(f"Ubaceno: {ubaceni_novac:.2f}KM", 10, 64, GREEN, BLACK)
            
            # Horizontalna linija
            self.tft.text("====================", 0, 90, WHITE, BLACK)
            
            # Lista proizvoda
            y = 118
            for p in podaci_baze["proizvodi"]:
                # Skraćujemo naziv na 8 karaktera da stane u red od 20 karaktera
                naziv_skracen = p['naziv'][:8]
                linija = f"{p['id']}.{naziv_skracen} {p['cijena']:.0f}KM ({p['stanje']})"
                self.tft.text(linija, 10, y, WHITE, BLACK)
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
            boje = [GREEN, CYAN, YELLOW, MAGENTA, RED, BLUE]
            boja_teksta = boje[frejm % len(boje)]
            
            # Brišemo srednji dio ekrana
            self.tft.fill_rect(0, 40, 320, 160, BLACK)
            
            x_pos = 10 + (frejm % 5) * 10
            y_pos = 60 + (frejm % 3) * 15
            
            self.tft.text("PAMETNI AUTOMAT", x_pos, y_pos, boja_teksta, BLACK)
            self.tft.text("Pridjite narudzbi!", 10 + ((frejm + 2) % 4) * 10, y_pos + 35, WHITE, BLACK)
            
            # Traka na dnu
            traka_x = (frejm * 12) % 280
            self.tft.fill_rect(0, 210, 320, 12, BLACK)
            self.tft.fill_rect(traka_x, 210, 40, 6, boja_teksta)
        else:
            if frejm % 10 == 0:
                print("[TFT] Prikazujem animaciju screensaver-a...")
