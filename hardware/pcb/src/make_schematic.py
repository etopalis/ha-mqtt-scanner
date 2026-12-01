# Φτιάχνει το σχηματικό της πλακέτας-βάσης (carrier) σε HTML, για εκτύπωση σε PDF.
# Χρήση: python3 make_schematic.py schematic.html
import sys

J1 = [("3V3", "+3V3"), ("RST", None), ("IO2", "IO2"), ("IO3", "IO3"), ("IO4", "IO4"), ("IO5", "IO5"),
      ("IO0", None), ("IO1", None), ("IO8", None), ("IO6", "IO6"), ("IO7", "IO7"), ("IO14", None),
      ("GND", "GND"), ("5V", "+5V"), ("GND", "GND")]
J3 = [("GND", "GND"), ("TX", None), ("RX", None), ("IO23", "LORA_MOSI"), ("IO22", "LORA_MISO"),
      ("IO21", "LORA_SCK"), ("IO20", "LORA_DIO0"), ("IO19", "LORA_RST"), ("IO18", "LORA_NSS"),
      ("IO15", None), ("IO9", None), ("GND", "GND"), ("IO13", None), ("IO12", None), ("GND", "GND")]
RA_L = [("GND", "GND"), ("GND", "GND"), ("3V3", "+3V3"), ("RESET", "LORA_RST"), ("DIO0", "LORA_DIO0"),
        ("DIO1", None), ("DIO2", None), ("DIO3", None)]
RA_R = [("GND", "GND"), ("NSS", "LORA_NSS"), ("MOSI", "LORA_MOSI"), ("MISO", "LORA_MISO"),
        ("SCK", "LORA_SCK"), ("DIO5", None), ("DIO4", None), ("GND", "GND")]

COL = {"+3V3": "#c0392b", "+5V": "#b9770e", "GND": "#555"}
def col(n): return COL.get(n, "#1d6fb8" if n and n.startswith("LORA") else "#12704f")

o = []
def T(x, y, s, size=10, anchor="start", weight=400, fill="#1f2933"):
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>')
def L(x1, y1, x2, y2, c="#1f2933", w=1.2): o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"/>')
def R(x, y, w, h, fill="#fffbea", stroke="#1f2933"): o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')

def netlabel(x, y, net, side):
    """Ετικέτα δικτύου στην άκρη ενός pin. side: 'L' = προς τα αριστερά, 'R' = προς τα δεξιά."""
    if net is None:
        d = -1 if side == "L" else 1
        L(x - 4, y - 4, x + 4, y + 4, "#999"); L(x - 4, y + 4, x + 4, y - 4, "#999")
        return
    c = col(net)
    if side == "L": T(x - 5, y + 3.5, net, 9.5, "end", 600, c)
    else: T(x + 5, y + 3.5, net, 9.5, "start", 600, c)

def ic(x, y, w, left, right, name, ref, pitch=20, padnames=None):
    h = pitch * max(len(left), len(right)) + 16
    R(x, y, w, h)
    T(x + w / 2, y - 8, ref, 11, "middle", 700); T(x + w / 2, y + h + 14, name, 10, "middle", 600)
    for i, (pin, net) in enumerate(left):
        py = y + 18 + i * pitch
        L(x - 26, py, x, py); T(x + 5, py + 3.5, pin, 9.5)
        if padnames: T(x - 13, py - 3, padnames[0][i], 7, "middle", 400, "#777")
        netlabel(x - 26, py, net, "L")
    for i, (pin, net) in enumerate(right):
        py = y + 18 + i * pitch
        L(x + w, py, x + w + 26, py); T(x + w - 5, py + 3.5, pin, 9.5, "end")
        if padnames: T(x + w + 13, py - 3, padnames[1][i], 7, "middle", 400, "#777")
        netlabel(x + w + 26, py, net, "R")

def header3(x, y, ref, sig, role):
    R(x, y, 46, 62, "#eaf4ff")
    T(x + 23, y - 6, ref, 10.5, "middle", 700)
    for i, (pin, net) in enumerate([("1 S", sig), ("2 V", "+3V3"), ("3 G", "GND")]):
        py = y + 14 + i * 18
        L(x - 22, py, x, py); T(x + 5, py + 3.5, pin, 9)
        netlabel(x - 22, py, net, "L")
    T(x + 12, y + 76, role[0], 8.3, "middle", 400, "#333"); T(x + 12, y + 88, role[1], 8.3, "middle", 400, "#333")

# ---------- φύλλο ----------
W, H = 1120, 800
o.append(f'<svg viewBox="0 0 {W} {H}" style="display:block;margin:0 auto;height:188mm;width:auto;font-family:Helvetica,Arial,sans-serif" xmlns="http://www.w3.org/2000/svg">')
o.append(f'<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="#fff" stroke="#1f2933" stroke-width="1.5"/>')
T(18, 28, "Πλακέτα-βάση LoRa + Zigbee (ίδιο PCB για Node A και Node B)", 15, "start", 700)
T(18, 44, "ESP32-C6-DevKitM-1 και Ra-02 breakout κουμπώνουν σε θηλυκά pin headers 2.54 mm", 10, "start", 400, "#52606d")

# U1 DevKitM-1
pads1 = ([f"J1-{i+1}" for i in range(15)], [f"J3-{i+1}" for i in range(15)])
ic(455, 90, 150, J1, J3, "ESP32-C6-DevKitM-1", "U1", 20, pads1)
T(530, 84 + 20 * 15 + 46, "κεραία WiFi/Zigbee: πάνω άκρη · USB: κάτω άκρη", 8.5, "middle", 400, "#777")

# U2 Ra-02
pads2 = ([str(i) for i in range(1, 9)], [str(i) for i in range(16, 8, -1)])
ic(850, 110, 130, RA_L, RA_R, "Ra-02 SX1278 breakout (433 MHz)", "U2", 20, pads2)

# Αποσύζευξη
bx, by = 800, 360
T(bx, by, "Αποσύζευξη κοντά στο 3V3 του U2", 10, "start", 700)
for i, (ref, val) in enumerate([("C1", "10 µF"), ("C2", "100 nF")]):
    x = bx + 30 + i * 110; y = by + 22
    L(x, y, x, y + 16); L(x - 12, y + 16, x + 12, y + 16, "#1f2933", 2); L(x - 12, y + 23, x + 12, y + 23, "#1f2933", 2); L(x, y + 23, x, y + 40)
    T(x, y - 4, "+3V3", 9.5, "middle", 600, col("+3V3")); T(x, y + 52, "GND", 9.5, "middle", 600, col("GND"))
    T(x + 18, y + 18, ref, 10, "start", 700); T(x + 18, y + 31, val, 9)

# Προαιρετική τροφοδοσία
px, py = 800, 470
T(px, py, "J_PWR (προαιρετικό): εξωτερική τροφοδοσία 5 V", 10, "start", 700)
R(px + 60, py + 14, 46, 44, "#eaf4ff")
for i, (pin, net) in enumerate([("1", "+5V"), ("2", "GND")]):
    yy = py + 28 + i * 18; L(px + 38, yy, px + 60, yy); T(px + 65, yy + 3.5, pin, 9); netlabel(px + 38, yy, net, "L")

# Βύσματα περιφερειακών P2..P7
roles = {"IO2": ("A: κουμπί LoRa", "B: LED LoRa"), "IO3": ("A: κουμπί Zigbee", "B: LED Zigbee"),
         "IO4": ("A: αισθητήρας νερού", "B: alarm φλόγας"), "IO5": ("A: ποτενσιόμετρο", "B: (RGB κόκκινο, JP1)"),
         "IO6": ("A: αισθητήρας φλόγας", "B: (RGB πράσινο, JP1)"), "IO7": ("A: ελεύθερο", "B: (RGB μπλε, JP1)")}
T(60, 82, "Βύσματα περιφερειακών 1x3 (S = σήμα, V = 3V3, G = GND)", 10, "start", 700)
for i, n in enumerate(["IO2", "IO3", "IO4", "IO5", "IO6", "IO7"]):
    header3(110 + (i % 2) * 170, 108 + (i // 2) * 112, "P" + n[2:], n, roles[n])

# RGB LED με jumpers
gx, gy = 60, 462
T(gx, gy, "RGB LED (μόνο για Node B: βάλε τα 3 jumpers στο JP1)", 10, "start", 700)
for i, (net, ref, lab, c) in enumerate([("IO5", "R1", "R", "#d33"), ("IO6", "R2", "G", "#2a2"), ("IO7", "R3", "B", "#36c")]):
    y = gy + 34 + i * 34
    netlabel(gx + 46, y, net, "L"); L(gx + 46, y, gx + 70, y)
    R(gx + 70, y - 8, 30, 16, "#eaf4ff"); T(gx + 85, y - 12, f"JP1 {2*i+1}-{2*i+2}", 7.5, "middle", 400, "#555")
    L(gx + 100, y, gx + 124, y); R(gx + 124, y - 7, 44, 14, "#fff"); T(gx + 146, y + 3.5, "220 Ω", 8.5, "middle"); T(gx + 146, y - 11, ref, 9, "middle", 700)
    L(gx + 168, y, gx + 226, y)
R(gx + 226, gy + 22, 96, 92, "#fffbea"); T(gx + 274, gy + 16, "D1", 10.5, "middle", 700)
for i, (lab, c) in enumerate([("R", "#d33"), ("G", "#2a2"), ("B", "#36c")]): T(gx + 234, gy + 37.5 + i * 34, lab, 10, "start", 700, c)
T(gx + 286, gy + 64, "RGB 5 mm", 8.5, "middle"); T(gx + 286, gy + 77, "κοινή κάθοδος", 8.5, "middle")
L(gx + 274, gy + 114, gx + 274, gy + 130); T(gx + 274, gy + 143, "GND", 9.5, "middle", 600, col("GND"))

# Κουμπιά πάνω στο PCB
kx, ky = 800, 590
T(kx, ky, "Κουμπιά 12 × 12 mm πάνω στο PCB (μόνο για Node A)", 10, "start", 700)
for i, (net, ref, lab) in enumerate([("IO2", "SW1", "κουμπί LoRa"), ("IO3", "SW2", "κουμπί Zigbee")]):
    y = ky + 30 + i * 40
    netlabel(kx + 46, y, net, "L"); L(kx + 46, y, kx + 80, y)
    o.append(f'<circle cx="{kx+84}" cy="{y}" r="3.5" fill="#fff" stroke="#1f2933" stroke-width="1.3"/><circle cx="{kx+116}" cy="{y}" r="3.5" fill="#fff" stroke="#1f2933" stroke-width="1.3"/>')
    L(kx + 86, y - 9, kx + 114, y - 3); L(kx + 120, y, kx + 150, y)
    T(kx + 100, y - 14, ref, 9.5, "middle", 700); T(kx + 80, y + 15, "pad 1", 7, "middle", 400, "#777"); T(kx + 120, y + 15, "pad 4", 7, "middle", 400, "#777")
    T(kx + 156, y + 3.5, "GND", 9.5, "start", 600, col("GND")); T(kx + 196, y + 3.5, lab, 9, "start", 400, "#333")
T(kx, ky + 104, "Εσωτερική pull-up του ESP32: στον κώδικα BTN_TO_GND 1.", 8.5, "start", 400, "#52606d")
T(kx, ky + 117, "Χρησιμοποίησε τα ΔΙΑΓΩΝΙΑ pads (1 και 4) του κουμπιού.", 8.5, "start", 400, "#52606d")

# Υπόμνημα
ly = 648
T(60, ly, "Υπόμνημα", 10, "start", 700)
for i, (c, t) in enumerate([(col("+3V3"), "+3V3: από το pin 3V3 της DevKitM-1 προς Ra-02 και βύσματα"), (col("GND"), "GND: κοινή γείωση (όλα τα G της DevKitM-1 και του Ra-02)"),
                            (col("LORA_SCK"), "LORA_*: SPI και σήματα ελέγχου προς το Ra-02"), (col("IO2"), "IO2…IO7: περιφερειακά (αισθητήρες, κουμπιά, LED)")]):
    L(60, ly + 16 + i * 16, 84, ly + 16 + i * 16, c, 3); T(92, ly + 19.5 + i * 16, t, 9)
L(64, ly + 84, 72, ly + 92, "#999"); L(64, ly + 92, 72, ly + 84, "#999"); T(92, ly + 91.5, "✕ = δεν συνδέεται (IO8 = RGB πάνω στην DevKitM-1, IO9 = BOOT, IO12/13 = USB, TX/RX = σειριακή)", 9)
T(60, ly + 112, "Μικροί γκρι αριθμοί = αριθμός pad στο footprint (J1-n / J3-n για την DevKitM-1, 1–16 για το Ra-02).", 9, "start", 400, "#52606d")
T(W - 18, H - 14, "thesis-lora-zigbee · carrier v1 · 27/11/2026", 8.5, "end", 400, "#777")
o.append("</svg>")
svg = "\n".join(o)

NET = [
 ("+3V3", "U1 J1-1 (3V3)", "U2 pad 3 · P2…P7 pin 2 · C1 · C2"),
 ("GND", "U1 J1-13, J1-15, J3-1, J3-12, J3-15", "U2 pads 1, 2, 9, 16 · P2…P7 pin 3 · C1 · C2 · D1 κάθοδος · J_PWR 2"),
 ("+5V", "U1 J1-14 (5V)", "J_PWR 1 (προαιρετικό)"),
 ("LORA_SCK", "U1 J3-6 (GPIO21)", "U2 pad 12 (SCK)"),
 ("LORA_MISO", "U1 J3-5 (GPIO22)", "U2 pad 13 (MISO)"),
 ("LORA_MOSI", "U1 J3-4 (GPIO23)", "U2 pad 14 (MOSI)"),
 ("LORA_NSS", "U1 J3-9 (GPIO18)", "U2 pad 15 (NSS)"),
 ("LORA_RST", "U1 J3-8 (GPIO19)", "U2 pad 4 (RESET)"),
 ("LORA_DIO0", "U1 J3-7 (GPIO20)", "U2 pad 5 (DIO0)"),
 ("IO2", "U1 J1-3", "P2 pin 1 · SW1 pad 1 (SW1 pad 4 → GND)"), ("IO3", "U1 J1-4", "P3 pin 1 · SW2 pad 1 (SW2 pad 4 → GND)"), ("IO4", "U1 J1-5", "P4 pin 1"),
 ("IO5", "U1 J1-6", "P5 pin 1 · JP1-1 (JP1-2 → R1 → D1 κόκκινο)"),
 ("IO6", "U1 J1-10", "P6 pin 1 · JP1-3 (JP1-4 → R2 → D1 πράσινο)"),
 ("IO7", "U1 J1-11", "P7 pin 1 · JP1-5 (JP1-6 → R3 → D1 μπλε)"),
]
BOM = [
 ("U1", "2 × θηλυκό pin header 1x15, 2.54 mm", "Υποδοχή για την ESP32-C6-DevKitM-1. Απόσταση σειρών 22,86 mm"),
 ("U2", "2 × θηλυκό pin header 1x8, 2.54 mm", "Υποδοχή για το Ra-02 breakout. Απόσταση σειρών 25,40 mm"),
 ("P2–P7, X1, X2", "8 θέσεις αισθητήρων, η καθεμία με δύο σειρές τρυπών ενωμένες παράλληλα", "Σειρά 2,54 mm: pin header 1x3 (ή βύσμα 2,5 mm). Σειρά 2,0 mm: βύσμα τύπου JST PH 3 pin (Gravity). Κολλάς όποιο θέλεις, ή και τα δύο"),
 ("J1B, J3B", "2 × pin header 1x15, 2.54 mm (θηλυκό ή αρσενικό)", "Δεύτερη σειρά δίπλα σε κάθε πλευρά της DevKitM-1: όλα τα pins του ESP32 με το όνομά τους τυπωμένο"),
 ("SW1–SW2", "2 × κουμπί (tact switch) 12 × 12 mm, διαμπερές, 4 πόδια", "Κουμπί LoRa και κουμπί Zigbee. Μόνο στο Node A. Στον κώδικα: <code>BTN_TO_GND 1</code>"),
 ("JP1", "1 × αρσενικό pin header 2x3 + 3 jumpers", "Συνδέει το RGB LED στα IO5/6/7. Μόνο στο Node B"),
 ("D1", "RGB LED 5 mm, κοινής καθόδου", "Αν είναι κοινής ανόδου: το κοινό πόδι στο +3V3 και RGB_COMMON_ANODE true"),
 ("R1–R3", "3 × αντίσταση 220 Ω", "Μία ανά χρώμα"),
 ("C1", "10 µF, 10 V ή παραπάνω", "Κοντά στο pin 3V3 του U2. Κρατάει την τάση όταν εκπέμπει το LoRa"),
 ("C2", "100 nF κεραμικός", "Δίπλα στον C1"),
 ("J_PWR", "αρσενικό pin header 1x2 (προαιρετικό)", "Τροφοδοσία 5 V χωρίς USB"),
]
row = lambda cells: "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
html = f'''<!doctype html><html lang="el"><head><meta charset="utf-8"><title>Σχηματικό carrier LoRa Zigbee</title><style>
@page{{size:A4 landscape;margin:9mm}}
body{{font-family:-apple-system,"Helvetica Neue",Arial,sans-serif;font-size:9.4pt;line-height:1.4;color:#1f2933;margin:0}}
h2{{font-size:13pt;margin:10pt 0 5pt;padding-bottom:3pt;border-bottom:2px solid #2f6fb5;break-after:avoid}}
table{{border-collapse:collapse;width:100%;margin:4pt 0;font-size:8.6pt}} th,td{{border:1px solid #cbd2d9;padding:3pt 6pt;text-align:left;vertical-align:top}} th{{background:#eef2f7}}
code{{font-family:Menlo,monospace;font-size:8.3pt;background:#eef2f7;padding:0 3px;border-radius:3px}}
.note{{background:#fff4d6;border-left:4px solid #e0a100;padding:5pt 9pt;margin:6pt 0;border-radius:3px}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:12pt}} .pb{{break-before:page}} table,.note{{break-inside:avoid}} ul{{margin:3pt 0 3pt 15pt;padding:0}} li{{margin:1.5pt 0}}
</style></head><body>
{svg}
<h2 class="pb">Λίστα συνδέσεων (netlist)</h2>
<table><tr><th style="width:13%">Δίκτυο</th><th style="width:30%">Από την DevKitM-1 (U1)</th><th>Προς</th></tr>{"".join(row(n) for n in NET)}</table>
<div class="two"><div>
<h2>Ποιο βύσμα, τι μπαίνει</h2>
<table><tr><th>Βύσμα</th><th>GPIO</th><th>Node A</th><th>Node B</th></tr>
{row(["P2","2","Κουμπί LoRa","LED LoRa"])}{row(["P3","3","Κουμπί Zigbee","LED Zigbee"])}{row(["P4","4","Αισθητήρας νερού (αναλογικό)","Alarm φλόγας"])}
{row(["P5","5","Ποτενσιόμετρο (αναλογικό)","RGB κόκκινο, μέσω JP1"])}{row(["P6","6","Αισθητήρας φλόγας (αναλογικό)","RGB πράσινο, μέσω JP1"])}{row(["P7","7","ελεύθερο","RGB μπλε, μέσω JP1"])}{row(["X1, X2","—","Ελεύθερες θέσεις: έχουν 3V3 και GND. Το σήμα το ενώνεις με καλώδιο σε όποιο GPIO θες, από τις σειρές J1B / J3B","το ίδιο"])}</table>
<p>Κάθε θέση έχει δύο σειρές τρυπών, ενωμένες μεταξύ τους: μία σε βήμα 2,54 mm και μία σε βήμα 2,0 mm. Στη μία κουμπώνει ο αισθητήρας, και η άλλη μένει ελεύθερη για μέτρηση ή για καλώδιο.</p>
<p>Σειρά pins σε κάθε βύσμα: <b>1 = σήμα, 2 = 3V3, 3 = GND</b>. Το 3V3 είναι στη μέση, οπότε αν μπει βύσμα ανάποδα δεν βραχυκυκλώνει η τροφοδοσία.</p>
</div><div>
<h2>Υλικά (BOM)</h2>
<table><tr><th style="width:12%">Θέση</th><th style="width:38%">Εξάρτημα</th><th>Σημείωση</th></tr>{"".join(row(b) for b in BOM)}</table>
</div></div>
<h2 class="pb">Footprints και διαστάσεις</h2>
<table><tr><th style="width:22%">Εξάρτημα</th><th>Διαστάσεις footprint</th><th style="width:30%">Πηγή</th></tr>
{row(["ESP32-C6-DevKitM-1","Πλακέτα 25,40 × 48,26 mm. Δύο σειρές 15 pins, απόσταση σειρών <b>22,86 mm</b>, βήμα 2,54 mm. Οι σειρές απέχουν 1,27 mm από τις πλάγιες άκρες. Το τελευταίο pin απέχει 11,125 mm από την άκρη των USB. Το module προεξέχει 5,37 mm πάνω από την πάνω άκρη (η κεραία)","Επίσημο σχέδιο διαστάσεων της Espressif"])}
{row(["Ra-02 SX1278 breakout","Δύο σειρές 8 pins, απόσταση σειρών <b>25,40 mm</b>, βήμα 2,54 mm. Πλακετάκι περίπου 20,4 × 27,7 mm. Αρίθμηση όπως σε ολοκληρωμένο: 1–8 κάτω από την αριστερή πλευρά, 9–16 πάνω από τη δεξιά","Φωτογραφία προϊόντος, εξάρτημα Fritzing, και μέτρηση στο πραγματικό module: 25,23 mm (27/11/2026). Η σειρά των pins ελέγχθηκε με φωτογραφία του module"])}
{row(["Κουμπί 12 × 12 mm","4 πόδια σε απόσταση <b>12,5 × 5,0 mm</b>, τρύπα 1,3 mm. Μακρόστενα pads 4,4 × 2,2 mm: το κουμπί κολλιέται είτε με τα πόδια περασμένα στις τρύπες είτε με τα πόδια επίπεδα πάνω στο pad. Σώμα 12 × 12 mm (μετρήθηκε 12,46 mm με το καπάκι)","Τυπικές διαστάσεις για tact switch 12 × 12. <b>Να ελεγχθεί με εκτύπωση 1:1 πριν την κατασκευή</b>"])}
{row(["Θέση αισθητήρα (διπλή)","Σειρά Α: 3 τρύπες σε βήμα 2,54 mm, τρύπα 1,0 mm. Σειρά Β, 2,54 mm πιο πάνω: 3 τρύπες σε βήμα 2,0 mm, τρύπα 0,8 mm","Μετρήθηκαν στα εξαρτήματα (27/11/2026): μαύρο header, κενό 2,04 mm ανάμεσα σε pins = βήμα 2,54 mm. Λευκό βύσμα 5 pins, 8 mm από το πρώτο ως το τελευταίο pin = βήμα 2,0 mm (τύπου JST PH)"])}
{row(["Τρύπες pin headers","Τρύπα 1,0 mm, pad 1,7 mm","Τυπικές τιμές για pins 0,64 mm"])}</table>
<p>Και τα τρία footprints, με τα σύμβολά τους, είναι στη βιβλιοθήκη <code>pcb/thesis_lora_zigbee.lbr</code> (μορφή Fusion / EAGLE).</p>
<div class="two"><div>
<h2>Κανόνες για το σχέδιο της πλακέτας</h2>
<ul>
<li><b>Κεραία του ESP32:</b> κανένας χαλκός, σε καμία στρώση, κάτω και γύρω από την κεραία. Το footprint έχει ήδη ζώνη απαγόρευσης (tRestrict / bRestrict). Το καλύτερο είναι η πάνω άκρη της DevKitM-1 να φτάνει στην άκρη του PCB, ώστε η κεραία να προεξέχει.</li>
<li><b>Κεραία του LoRa:</b> τουλάχιστον 25–30 mm μακριά από την κεραία του ESP32, και να βγαίνει προς την αντίθετη πλευρά.</li>
<li><b>C1 και C2:</b> όσο πιο κοντά γίνεται στο pin 3V3 του Ra-02 (pad 3).</li>
<li><b>Πλάτος γραμμών:</b> 0,5 mm ή παραπάνω για +3V3, +5V και GND, 0,25 mm για τα σήματα.</li>
<li><b>Γείωση:</b> επίπεδο GND στην κάτω στρώση, εκτός από τη ζώνη της κεραίας.</li>
<li><b>USB:</b> η κάτω άκρη της DevKitM-1 προς την άκρη του PCB, για να φτάνει το καλώδιο.</li>
<li><b>Στήριξη:</b> 4 τρύπες M3 (3,2 mm) στις γωνίες. Μέγεθος πλακέτας στο πρόχειρο σχέδιο: 100 × 50 mm.</li>
</ul></div><div>
<h2>Πριν στείλεις για κατασκευή</h2>
<ul>
<li>Τύπωσε το σχέδιο της πλακέτας σε χαρτί σε κλίμακα 1:1 και ακούμπησε πάνω του την DevKitM-1 και το Ra-02, να δεις ότι ταιριάζουν οι τρύπες.</li>
<li>Έλεγξε τη σειρά των καλωδίων στα βύσματα των Gravity modules. Αν θες να κουμπώνει το καλώδιο Gravity απευθείας, βάλε JST PH 2.0 3 pin αντί για pin header, με την ίδια σειρά σημάτων.</li>
<li>Τρέξε ERC στο σχηματικό και DRC στην πλακέτα με τους κανόνες του εργοστασίου.</li>
</ul>
<div class="note"><b>Κώδικας:</b> το PCB έχει NSS στο GPIO 18 και RST στο GPIO 19. Στο <code>noteb.ino</code> αυτά είναι τώρα ανάποδα, επειδή έτσι είναι τα καλώδια στο breadboard. Με το PCB βάλε <code>LORA_NSS 18</code> και <code>LORA_RST 19</code>.</div>
</div></div>
</body></html>'''
open(sys.argv[1], "w", encoding="utf-8").write(html)
print("written", sys.argv[1])
