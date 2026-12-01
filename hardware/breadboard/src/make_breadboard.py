# Φτιάχνει εικόνες "σύνδεση σε breadboard" για το Node A και το Node B (SVG).
# Χρήση: python3 make_breadboard.py <φάκελος εξόδου>
import sys, os

P = 18                      # απόσταση τρυπών σε pixel (= 2.54 mm)
BX0 = 120                   # x της στήλης 1
def hx(c): return BX0 + (c - 1) * P
ROW = {"a": 338, "b": 356, "c": 374, "d": 392, "e": 410, "f": 464, "g": 482, "h": 500, "i": 518, "j": 536}
TP, TM, BP, BM = 284, 302, 572, 590          # ράγες: πάνω +, πάνω −, κάτω +, κάτω −
NCOL = 58
W, H = 1280, 930

RED, BLK = "#d63031", "#2d3436"
C = {"IO2": "#f39c12", "IO3": "#8e44ad", "IO4": "#16a085", "IO5": "#e84393", "IO6": "#27ae60", "IO7": "#2980b9",
     "NSS": "#f1c40f", "MOSI": "#27ae60", "MISO": "#2980b9", "SCK": "#e67e22", "RST": "#8e44ad", "DIO0": "#795548"}

# pins της DevKitM-1: στήλες 16..30 (κεραία δεξιά, USB αριστερά)
J1 = ["3V3", "RST", "2", "3", "4", "5", "0", "1", "8", "6", "7", "14", "G", "5V", "G"]          # πάνω σειρά (row b), από δεξιά προς αριστερά
J3 = ["G", "TX", "RX", "23", "22", "21", "20", "19", "18", "15", "9", "G", "13", "12", "G"]     # κάτω σειρά (row i)
def colJ1(name): return 30 - J1.index(name)
def colJ3(name): return 30 - J3.index(name)


class Svg:
    def __init__(s): s.o = []
    def add(s, x): s.o.append(x)
    def rect(s, x, y, w, h, fill, stroke="none", rx=0, sw=1, extra=""):
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')
    def text(s, x, y, t, size=11, anchor="start", weight=400, fill="#1f2933", extra=""):
        s.add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}" {extra}>{t}</text>')
    def line(s, x1, y1, x2, y2, c, w=1): s.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')
    def circle(s, x, y, r, fill, stroke="none", sw=1): s.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def wire(s, pts, color, w=4):
        d = " ".join(f"{x},{y}" for x, y in pts)
        s.add(f'<polyline points="{d}" fill="none" stroke="#ffffff" stroke-width="{w+3.5}" stroke-linejoin="round" stroke-linecap="round" opacity="0.95"/>')
        s.add(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')
        for x, y in (pts[0], pts[-1]): s.circle(x, y, 3.2, "#3b3b3b")
    def pill(s, x, y, t, fill="#1f2933"):
        w = 7.2 * len(t) + 12
        s.rect(x - w / 2, y - 9, w, 18, fill, "#ffffff", 9, 1.2); s.text(x, y + 4, t, 10.5, "middle", 700, "#ffffff")


def breadboard(s):
    s.rect(BX0 - 26, 262, (NCOL - 1) * P + 52, 352, "#f3f1ea", "#c9c5b8", 8, 1.5)
    s.rect(BX0 - 26, 428, (NCOL - 1) * P + 52, 18, "#e6e3d8")                      # κεντρικό κανάλι
    for y, col in ((TP - 11, RED), (TM + 11, "#2f6fb5"), (BP - 11, RED), (BM + 11, "#2f6fb5")):
        s.line(BX0 - 8, y, hx(NCOL) + 8, y, col, 1.6)
    for y, sign, col in ((TP, "+", RED), (TM, "−", "#2f6fb5"), (BP, "+", RED), (BM, "−", "#2f6fb5")):
        s.text(BX0 - 20, y + 4, sign, 12, "middle", 700, col); s.text(hx(NCOL) + 20, y + 4, sign, 12, "middle", 700, col)
        for c in range(1, NCOL + 1):
            if (c - 1) % 6 != 5: s.rect(hx(c) - 3, y - 3, 6, 6, "#3b3b3b", rx=1)
    for r, y in ROW.items():
        s.text(BX0 - 20, y + 3.5, r, 8.5, "middle", 400, "#9a968a")
        for c in range(1, NCOL + 1): s.rect(hx(c) - 3, y - 3, 6, 6, "#3b3b3b", rx=1)
    for c in range(5, NCOL + 1, 5):
        s.text(hx(c), ROW["a"] - 12, str(c), 8, "middle", 400, "#9a968a"); s.text(hx(c), ROW["j"] + 18, str(c), 8, "middle", 400, "#9a968a")


def devkit(s):
    x0, x1, y0, y1 = hx(16) - 79, hx(30) + 11, ROW["b"] - 9, ROW["i"] + 9
    for yc in (ROW["b"] + 30, ROW["i"] - 30):                                       # δύο USB-C
        s.rect(x0 - 9, yc - 16, 34, 32, "#c8ccd0", "#8f959b", 4, 1.2)
    s.rect(x0, y0, x1 - x0, y1 - y0, "#151515", "#000", 5, 1.2)
    ym = (ROW["b"] + ROW["i"]) / 2
    s.rect(x1 - 79, ym - 47, 117, 94, "#d9dcdf", "#8f959b", 3, 1.2)                 # module ESP32-C6-MINI-1
    s.rect(x1, ym - 47, 38, 94, "#22313f", "#8f959b", 3, 1.2)                       # περιοχή κεραίας
    z = " ".join(f"{x1 + 6 + (i % 2) * 26},{ym - 38 + i * 9.5}" for i in range(9))
    s.add(f'<polyline points="{z}" fill="none" stroke="#e1b12c" stroke-width="2.2"/>')
    s.text(x1 - 40, ym - 6, "ESP32-C6", 10.5, "middle", 700, "#333"); s.text(x1 - 40, ym + 8, "MINI-1", 9.5, "middle", 400, "#333")
    s.text(x0 + 60, ym - 2, "ESP32-C6-DevKitM-1", 10, "start", 700, "#f1f1f1"); s.text(x0 + 60, ym + 12, "WiFi + Zigbee", 8.5, "start", 400, "#bbb")
    for xb, lab in ((x0 + 52, "RST"), (x0 + 52, "BOOT")): pass
    s.rect(x0 + 30, ym - 40, 16, 16, "#444", "#888", 2); s.text(x0 + 38, ym - 46, "RST", 6.5, "middle", 400, "#ddd")
    s.rect(x0 + 30, ym + 24, 16, 16, "#444", "#888", 2); s.text(x0 + 38, ym + 50, "BOOT", 6.5, "middle", 400, "#ddd")
    s.text(x0 - 4, ROW["b"] + 8, "USB", 7, "end", 400, "#666")
    for i, n in enumerate(J1):
        x = hx(30 - i); s.circle(x, ROW["b"], 4.6, "#e1b12c", "#7d6608"); s.text(x, ROW["b"] + 17, n, 7.2, "middle", 700, "#f5f5f5")
    for i, n in enumerate(J3):
        x = hx(30 - i); s.circle(x, ROW["i"], 4.6, "#e1b12c", "#7d6608"); s.text(x, ROW["i"] - 11, n, 7.2, "middle", 700, "#f5f5f5")


def gravity(s, xm, title, gpio, icon, sig_right=False):
    """Gravity module πάνω από το breadboard. Επιστρέφει x των S, +, − στο βύσμα του."""
    y0 = 66
    s.rect(xm - 66, y0, 132, 98, "#fdfdfd", "#9aa5b1", 8, 1.4)
    s.rect(xm - 66, y0, 132, 20, "#2f3640", "#2f3640", 8); s.rect(xm - 66, y0 + 12, 132, 8, "#2f3640")
    s.text(xm, y0 + 14, "Gravity", 9, "middle", 700, "#fff")
    kind, col = icon
    if kind == "btn": s.circle(xm, y0 + 46, 14, "#dfe6e9", "#636e72", 1.5); s.circle(xm, y0 + 46, 8.5, col, "#333")
    elif kind == "led": s.circle(xm, y0 + 46, 12, col, "#555", 1.2); s.circle(xm - 4, y0 + 42, 3.2, "#ffffff")
    elif kind == "pot": s.circle(xm, y0 + 46, 14, "#b2bec3", "#636e72", 1.5); s.line(xm, y0 + 46, xm + 8, y0 + 37, "#2d3436", 3)
    elif kind == "water":
        for k in range(-3, 4): s.line(xm + k * 6, y0 + 32, xm + k * 6, y0 + 60, "#b7950b" if k % 2 else "#d4ac0d", 3)
    elif kind == "flame": s.rect(xm - 7, y0 + 30, 14, 26, "#111", "#555", 6); s.circle(xm, y0 + 37, 3, "#555")
    s.text(xm, y0 + 76, title, 10.5, "middle", 700); s.text(xm, y0 + 89, gpio, 9, "middle", 400, "#52606d")
    s.rect(xm - 22, y0 + 94, 44, 12, "#f5f6fa", "#636e72", 2)
    xs = (xm + 12, xm, xm - 12) if sig_right else (xm - 12, xm, xm + 12)            # S, +, −
    for x, lab in zip(xs, ("S", "+", "−")): s.text(x, y0 + 103.5, lab, 7.5, "middle", 700, "#2d3436")
    return xs[0], xs[1], xs[2], y0 + 106


def ra02(s):
    mx, my = 460, 700
    s.rect(mx, my, 196, 120, "#1e4fa3", "#12326b", 6, 1.5)
    s.rect(mx + 36, my + 30, 124, 60, "#d9dcdf", "#8f959b", 3, 1.2)
    s.text(mx + 98, my + 56, "Ra-02", 12, "middle", 700, "#333"); s.text(mx + 98, my + 71, "SX1278 · 433 MHz", 8.5, "middle", 400, "#333")
    s.circle(mx + 52, my + 46, 6, "#e1b12c", "#7d6608"); s.circle(mx + 52, my + 46, 2, "#7d6608")
    near = ["GND", "NSS", "MOSI", "MISO", "SCK", "DIO5", "DIO4", "GND"]
    far = ["GND", "GND", "3.3V", "RST", "DIO0", "DIO1", "DIO2", "DIO3"]
    pos = {}
    for k in range(8):
        x = mx + 14 + 24 * k
        s.circle(x, my + 12, 4.6, "#cfd3d6", "#555"); s.text(x, my + 26, near[k], 6.8, "middle", 700, "#fff")
        s.circle(x, my + 108, 4.6, "#cfd3d6", "#555"); s.text(x, my + 99, far[k], 6.8, "middle", 700, "#fff")
        pos.setdefault(("n", near[k]), []).append((x, my + 12)); pos.setdefault(("f", far[k]), []).append((x, my + 108))
    s.text(mx - 44, my + 50, "LoRa: Ra-02 (SX1278)", 11.5, "end", 700)
    s.text(mx - 44, my + 65, "σε πλακετάκι-προσαρμογέα 2 × 8 pins", 9.5, "end", 400, "#52606d")
    s.text(mx - 44, my + 79, "βίδωσε την κεραία 433 MHz", 9.5, "end", 400, "#52606d")
    s.text(mx - 44, my + 92, "πριν δώσεις ρεύμα", 9.5, "end", 400, "#52606d")
    return pos


def common(s, title, subtitle):
    s.add(f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg" style="font-family:Helvetica,Arial,sans-serif">')
    s.rect(0, 0, W, H, "#ffffff")
    s.text(40, 34, title, 19, "start", 700); s.text(40, 53, subtitle, 11.5, "start", 400, "#52606d")
    s.text(hx(NCOL) + 8, 256, "πάνω ράγες: 3,3 V και GND", 10, "end", 700, RED)
    s.text(hx(NCOL) + 8, 632, "κάτω ράγες: 3,3 V και GND", 10, "end", 700, RED)
    breadboard(s); devkit(s)
    pos = ra02(s)
    a, j = ROW["a"], ROW["j"]
    # --- τροφοδοσία από την DevKitM-1 προς τις ράγες
    s.wire([(hx(30), a), (hx(30), a - 14), (hx(31), a - 22), (hx(31), TP)], RED)     # 3V3 -> πάνω + (στήλη 31)
    s.wire([(hx(18), a), (hx(18), a - 14), (hx(17), a - 22), (hx(17), TM)], BLK)     # G (J1-13) -> πάνω − (στήλη 17)
    s.wire([(hx(19), j), (hx(19), BM)], BLK)                                         # G (J3-12) -> κάτω −
    s.wire([(hx(56), TP), (hx(56), 276), (hx(NCOL) + 44, 276), (hx(NCOL) + 44, 580), (hx(56), 580), (hx(56), BP)], RED)     # + πάνω -> + κάτω
    s.wire([(hx(57), TM), (hx(57), 310), (hx(NCOL) + 56, 310), (hx(NCOL) + 56, 598), (hx(57), 598), (hx(57), BM)], BLK)     # − πάνω -> − κάτω
    s.pill(hx(31) + 28, a - 30, "3V3", RED); s.pill(hx(17) - 30, a - 22, "GND"); s.pill(hx(19) - 30, j + 30, "GND")
    # --- LoRa (κάτω σειρά της DevKitM-1)
    n = lambda k: pos[("n", k)]; f = lambda k: pos[("f", k)]
    x, y = n("NSS")[0];  s.wire([(x, y), (x, j)], C["NSS"])                                                     # NSS -> GPIO18 (στήλη 22)
    x, y = n("MOSI")[0]; s.wire([(x, y), (x, 650), (hx(27), 650), (hx(27), j)], C["MOSI"])                      # MOSI -> GPIO23
    x, y = n("MISO")[0]; s.wire([(x, y), (x, 670), (hx(26), 670), (hx(26), j)], C["MISO"])                      # MISO -> GPIO22
    x, y = n("SCK")[0];  s.wire([(x, y), (x, 688), (hx(25), 688), (hx(25), j)], C["SCK"])                       # SCK -> GPIO21
    x, y = f("RST")[0];  s.wire([(x, y), (x, 856), (430, 856), (430, 628), (hx(23), 628), (hx(23), j)], C["RST"])   # RST -> GPIO19
    x, y = f("DIO0")[0]; s.wire([(x, y), (x, 844), (442, 844), (442, 638), (hx(24), 638), (hx(24), j)], C["DIO0"])  # DIO0 -> GPIO20
    x, y = f("3.3V")[0]; s.wire([(x, y), (x, 868), (hx(33), 868), (hx(33), BP)], RED)                           # 3.3V -> κάτω +
    x, y = n("GND")[1];  s.wire([(x, y), (x, 696), (hx(31), 696), (hx(31), BM)], BLK)                           # GND -> κάτω −
    # --- πίνακας συνδέσεων LoRa
    tx, ty = 800, 690
    s.rect(tx - 14, ty - 20, 400, 178, "#f7f9fb", "#cbd2d9", 8)
    s.text(tx, ty, "Συνδέσεις LoRa (Ra-02 → DevKitM-1)", 11.5, "start", 700)
    rows = [("NSS", "GPIO 18"), ("MOSI", "GPIO 23"), ("MISO", "GPIO 22"), ("SCK", "GPIO 21"), ("RST", "GPIO 19"), ("DIO0", "GPIO 20")]
    for i, (k, g) in enumerate(rows):
        xx, yy = tx + (i % 2) * 190, ty + 22 + (i // 2) * 20
        s.line(xx, yy - 4, xx + 26, yy - 4, C[k], 5); s.text(xx + 34, yy, f"{k} → {g}", 10.5)
    s.line(tx, ty + 80, tx + 26, ty + 80, RED, 5); s.text(tx + 34, ty + 84, "3.3V → ράγα + (3,3 V, ΟΧΙ 5 V)", 10.5)
    s.line(tx, ty + 100, tx + 26, ty + 100, BLK, 5); s.text(tx + 34, ty + 104, "GND → ράγα −", 10.5)
    s.text(tx, ty + 128, "Κάθε module: κόκκινο → ράγα +, μαύρο → ράγα −,", 9.5, "start", 400, "#52606d")
    s.text(tx, ty + 142, "χρωματιστό = σήμα προς το GPIO που γράφει.", 9.5, "start", 400, "#52606d")


def railcol(c, step):
    """Οι ράγες έχουν τρύπες σε ομάδες των 5: αν η στήλη c δεν έχει τρύπα, πάμε στην επόμενη."""
    while (c - 1) % 6 == 5: c += step
    return c


def periph(s, xm, title, gpio_name, icon, lane, sig_right=False, pcol=None, mcol=None):
    xs, xp, xn, yb = gravity(s, xm, title, f"σήμα → GPIO {gpio_name[2:]}", icon, sig_right)
    tgt = hx(colJ1(gpio_name[2:]))
    step = 1 if xn > xp else -1                       # το − πάει από την ίδια μεριά που είναι και στο βύσμα
    pcol = railcol(round((xp - BX0) / P) + 1, -step); mcol = railcol(pcol + step, step)
    s.wire([(xp, yb), (xp, yb + 8), (hx(pcol), yb + 16), (hx(pcol), TP)], RED)
    s.wire([(xn, yb), (xn, yb + 8), (hx(mcol), yb + 16), (hx(mcol), TM)], BLK)
    s.wire([(xs, yb), (xs, lane), (tgt, lane), (tgt, ROW["a"])], C[gpio_name])


def node_a():
    s = Svg()
    common(s, "Node A: αισθητήρες και κουμπιά", "ESP32-C6-DevKitM-1 · Ra-02 (LoRa) · DFRobot Gravity modules · στέλνει με LoRa και Zigbee, χωρίς WiFi")
    periph(s, 250, "Αισθητήρας φλόγας", "IO6", ("flame", ""), 204, sig_right=True)
    periph(s, 520, "Ποτενσιόμετρο", "IO5", ("pot", ""), 204, sig_right=True)
    periph(s, 690, "Αισθητήρας νερού", "IO4", ("water", ""), 204)
    periph(s, 850, "Κουμπί Zigbee", "IO3", ("btn", "#6c5ce7"), 218)
    periph(s, 1010, "Κουμπί LoRa", "IO2", ("btn", "#f39c12"), 232)
    s.add("</svg>"); return "\n".join(s.o)


def node_b():
    s = Svg()
    common(s, "Node B: gateway προς MQTT", "ESP32-C6-DevKitM-1 · Ra-02 (LoRa) · Gravity LED modules · RGB LED 4 ποδιών · λαμβάνει LoRa και Zigbee, στέλνει με WiFi")
    periph(s, 690, "Alarm φλόγας (LED)", "IO4", ("led", "#e74c3c"), 204)
    periph(s, 850, "LED Zigbee", "IO3", ("led", "#6c5ce7"), 218)
    periph(s, 1010, "LED LoRa", "IO2", ("led", "#f39c12"), 232)
    a, b, f, g, j = ROW["a"], ROW["b"], ROW["f"], ROW["g"], ROW["j"]
    # RGB LED: αντιστάσεις στις στήλες 4, 6, 7 και κοινό πόδι στη στήλη 5
    for gp, col, lane, lab in (("IO5", 4, 232, "R"), ("IO6", 6, 241, "G"), ("IO7", 7, 250, "B")):
        src = hx(colJ1(gp[2:]))
        s.wire([(src, a), (src, lane), (hx(col), lane), (hx(col), a)], C[gp])
        x = hx(col)
        s.line(x, b, x, f, "#9aa0a6", 2.2); s.rect(x - 5.5, 386, 11, 44, "#e8d2a6", "#a17f4a", 4, 1)
        for k, bc in enumerate(("#c0392b", "#c0392b", "#6d4c41", "#d4ac0d")): s.rect(x - 5.5, 392 + k * 8.5, 11, 3.5, bc)
        s.circle(x, b, 3.2, "#3b3b3b"); s.circle(x, f, 3.2, "#3b3b3b")
        s.line(x, g, x, 498, "#9aa0a6", 2.2); s.circle(x, g, 3.2, "#3b3b3b"); s.text(x, g - 7, lab, 8, "middle", 700, "#333")
    s.line(hx(5), g, hx(5), 498, "#9aa0a6", 2.2); s.circle(hx(5), g, 3.2, "#3b3b3b"); s.text(hx(5), g - 7, "−", 9, "middle", 700, "#333")
    cx = (hx(4) + hx(7)) / 2
    s.circle(cx, 512, 18, "#f5f6fa", "#636e72", 1.5)
    for dx, dy, cc in ((-6, -3, "#e74c3c"), (6, -3, "#27ae60"), (0, 7, "#2980b9")): s.circle(cx + dx, 512 + dy, 4.2, cc)
    s.wire([(hx(5), j), (hx(5), BM)], BLK)
    s.text(hx(1) - 6, 250, "3 × 220 Ω", 9.5, "start", 700); s.text(cx, 654, "RGB LED (κοινή κάθοδος)", 10, "middle", 700)
    s.text(cx, 668, "R → GPIO 5 · G → GPIO 6 · B → GPIO 7", 9, "middle", 400, "#52606d"); s.text(cx, 681, "κοινό (μακρύ) πόδι → ράγα −", 9, "middle", 400, "#52606d")
    s.add("</svg>"); return "\n".join(s.o)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for name, fn in (("breadboard_node_a", node_a), ("breadboard_node_b", node_b)):
        open(os.path.join(out, name + ".svg"), "w", encoding="utf-8").write(fn()); print("written", name)
