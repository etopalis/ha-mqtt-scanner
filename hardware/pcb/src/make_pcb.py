# Σχέδιο της πλακέτας-βάσης (carrier): θέσεις εξαρτημάτων, διαδρομές χαλκού,
# αυτόματος έλεγχος αποστάσεων και εικόνα (SVG).
# Χρήση: python3 make_pcb.py <φάκελος εξόδου>
# Όλες οι διαστάσεις σε mm. Αρχή (0,0) κάτω αριστερά, y προς τα πάνω.
import sys, os, math, itertools

W, H = 100.0, 50.0          # μέγεθος πλακέτας
CLEAR = 0.20                # ελάχιστη απόσταση χαλκού διαφορετικών δικτύων

pads = []                   # (x, y, διάμετρος, δίκτυο, ref)
segs = []                   # (δίκτυο, layer 'T'/'B', πλάτος, [(x, y), ...])
_nc = itertools.count()
def pad(x, y, net, ref, dia=1.7): pads.append((x, y, dia, net or f"nc{next(_nc)}", ref))
def seg(net, layer, w, *pts): segs.append((net, layer, w, list(pts)))

# ---------- U1: ESP32-C6-DevKitM-1 (J1 αριστερά x=17.78, J3 δεξιά x=40.64) ----------
J1 = ["+3V3", "EN", "IO2", "IO3", "IO4", "IO5", "IO0", "IO1", "IO8", "IO6", "IO7", "IO14", "GND", "+5V", "GND"]
J3 = ["GND", "TX", "RX", "MOSI", "MISO", "SCK", "DIO0", "RST", "NSS", "IO15", "IO9", "GND", "IO13", "IO12", "GND"]
J1N = ["3V3", "RST", "IO2", "IO3", "IO4", "IO5", "IO0", "IO1", "IO8", "IO6", "IO7", "IO14", "GND", "5V", "GND"]      # ονόματα που τυπώνονται στο PCB
J3N = ["GND", "TX", "RX", "IO23", "IO22", "IO21", "IO20", "IO19", "IO18", "IO15", "IO9", "GND", "IO13", "IO12", "GND"]
XB1, XB3 = 15.24, 43.18      # δεύτερες σειρές τρυπών (breakout) δίπλα στα J1 και J3: κάθε pin του ESP32 βγαίνει έξω με το όνομά του
for k in range(15):
    y = round(48.26 - 2.54 * k, 2)
    pad(17.78, y, J1[k], "U1"); pad(40.64, y, J3[k], "U1")
    pad(XB1, y, J1[k], "J1B"); pad(XB3, y, J3[k], "J3B")
# ---------- U2: Ra-02 breakout (αριστερή σειρά x=50.80, δεξιά x=76.20) ----------
RL = ["GND", "GND", "+3V3", "RST", "DIO0", None, None, None]
RR = ["GND", "NSS", "MOSI", "MISO", "SCK", None, None, "GND"]
RLN = ["GND", "GND", "3.3V", "RST", "DIO0", "DIO1", "DIO2", "DIO3"]; RRN = ["GND", "NSS", "MOSI", "MISO", "SCK", "DIO5", "DIO4", "GND"]
for r in range(8):
    y = round(45.72 - 2.54 * r, 2)
    pad(50.80, y, RL[r], "U2"); pad(76.20, y, RR[r], "U2")
# ---------- P2..P7: βύσματα περιφερειακών (S, V, G) ----------
# Κάθε θέση έχει ΔΥΟ σειρές τρυπών ενωμένες παράλληλα:
#   σειρά 2.54 mm (pin header ή βύσμα 2.5 mm)  και, 2.54 mm πιο πάνω, σειρά 2.0 mm (βύσμα τύπου JST PH / Gravity).
# X1, X2 = ελεύθερες θέσεις: έχουν 3V3 και GND, το σήμα τους δεν πάει πουθενά (το ενώνεις με καλώδιο σε όποιο GPIO θες).
PORTS = [("P2", 43.18, "IO2"), ("P3", 38.10, "IO3"), ("P4", 33.02, "IO4"), ("P5", 27.94, "IO5"),
         ("P6", 22.86, "IO6"), ("P7", 17.78, "IO7"), ("X1", 12.70, "X1"), ("X2", 7.62, "X2")]
PHD = 1.5                    # διάμετρος pad για τη σειρά 2.0 mm (τρύπα 0.8)
for ref, y, net in PORTS:
    pad(10.16, y, net, ref); pad(7.62, y, "+3V3", ref); pad(5.08, y, "GND", ref)
    yp = round(y + 2.54, 2)
    pad(10.0, yp, net, ref, PHD); pad(8.0, yp, "+3V3", ref, PHD); pad(6.0, yp, "GND", ref, PHD)
pad(13.34, 3.81, "+5V", "J_PWR"); pad(10.80, 3.81, "GND", "J_PWR")
# ---------- JP1, R1-R3, D1 (RGB) ----------
for x, n, o in ((50.80, "IO5", "LR"), (53.34, "IO6", "LG"), (55.88, "IO7", "LB")):
    pad(x, 12.70, n, "JP1"); pad(x, 15.24, o, "JP1")
for y, a, b, ref in ((20.32, "LR", "DR", "R1"), (16.51, "LG", "DG", "R2"), (12.70, "LB", "DB", "R3")):
    pad(58.42, y, a, ref); pad(66.04, y, b, ref)
for y, n in ((20.32, "DR"), (17.78, "GND"), (15.24, "DG"), (12.70, "DB")): pad(72.39, y, n, "D1")
# ---------- C1, C2 ----------
pad(48.26, 21.59, "+3V3", "C1"); pad(48.26, 19.05, "GND", "C1")
pad(53.34, 31.75, "+3V3", "C2"); pad(55.88, 31.75, "GND", "C2")
# ---------- SW1, SW2: κουμπιά 12x12 (διαγώνια pads: 1 = σήμα, 4 = GND) ----------
SW = {"SW1": (89.0, 38.0, "IO2"), "SW2": (89.0, 16.0, "IO3")}
for ref, (cx, cy, net) in SW.items():
    pad(cx - 6.25, cy + 2.5, net, ref, 2.2); pad(cx + 6.25, cy + 2.5, None, ref, 2.2)
    pad(cx - 6.25, cy - 2.5, None, ref, 2.2); pad(cx + 6.25, cy - 2.5, "GND", ref, 2.2)
SWL = 1.1                    # μισό επιπλέον μήκος των μακρόστενων pads των κουμπιών
HOLES = [(3.5, 3.5), (3.0, 47.5), (96.5, 3.5), (96.5, 46.5)]

# ---------- ΔΙΑΔΡΟΜΕΣ: πάνω στρώση ----------
S, PW = 0.25, 0.5
for k in range(15):                                   # κάθε pin της DevKitM-1 -> η τρύπα breakout δίπλα του
    y = round(48.26 - 2.54 * k, 2)
    if J1[k] != "GND": seg(J1[k], "T", PW if J1[k] in ("+3V3", "+5V") else S, (17.78, y), (XB1, y))
    if J3[k] != "GND": seg(J3[k], "T", S, (40.64, y), (XB3, y))
seg("IO2", "T", S, (XB1, 43.18), (10.16, 43.18))
seg("IO3", "T", S, (XB1, 40.64), (10.0, 40.64))
seg("IO4", "T", S, (XB1, 38.10), (12.70, 35.56), (10.0, 35.56))
seg("IO5", "T", S, (XB1, 35.56), (10.16, 30.48), (10.0, 30.48))
seg("IO6", "T", S, (XB1, 25.40), (10.0, 25.40))
seg("IO7", "T", S, (XB1, 22.86), (12.70, 20.32), (10.0, 20.32))
for ref, y, net in PORTS:                              # παράλληλη ένωση των δύο σειρών κάθε θέσης
    seg(net, "T", S, (10.16, y), (10.0, round(y + 2.54, 2)))
    seg("+3V3", "T", 0.4, (7.62, y), (8.0, round(y + 2.54, 2)))
seg("+3V3", "T", PW, (7.62, 7.62), (7.62, 48.26), (XB1, 48.26))
seg("+5V", "T", PW, (XB1, 15.24), (13.34, 13.34), (13.34, 3.81))
seg("IO5", "T", S, (17.78, 35.56), (25.40, 35.56), (25.40, 8.89), (50.80, 8.89), (50.80, 12.70))
seg("IO6", "T", S, (17.78, 25.40), (22.86, 25.40), (22.86, 7.62), (53.34, 7.62), (53.34, 12.70))
seg("IO7", "T", S, (17.78, 22.86), (20.32, 22.86), (20.32, 6.35), (55.88, 6.35), (55.88, 12.70))
seg("LR", "T", S, (50.80, 15.24), (50.80, 17.78), (53.34, 20.32), (58.42, 20.32))
seg("LG", "T", S, (53.34, 15.24), (54.61, 16.51), (58.42, 16.51))
seg("LB", "T", S, (55.88, 15.24), (58.42, 12.70))
seg("DR", "T", S, (66.04, 20.32), (72.39, 20.32))
seg("DG", "T", S, (66.04, 16.51), (69.85, 16.51), (71.12, 15.24), (72.39, 15.24))
seg("DB", "T", S, (66.04, 12.70), (72.39, 12.70))
seg("MOSI", "T", S, (XB3, 40.64), (44.45, 41.91), (52.07, 41.91), (53.34, 40.64), (76.20, 40.64))
seg("MISO", "T", S, (XB3, 38.10), (44.45, 39.37), (52.07, 39.37), (53.34, 38.10), (76.20, 38.10))
seg("SCK", "T", S, (XB3, 35.56), (44.45, 36.83), (52.07, 36.83), (53.34, 35.56), (76.20, 35.56))
seg("DIO0", "T", S, (XB3, 33.02), (45.72, 33.02), (48.26, 35.56), (50.80, 35.56))
seg("NSS", "T", S, (XB3, 27.94), (45.72, 25.40), (78.74, 25.40), (78.74, 43.18), (76.20, 43.18))
# ---------- ΔΙΑΔΡΟΜΕΣ: κάτω στρώση (το υπόλοιπο της κάτω στρώσης είναι επίπεδο GND) ----------
seg("+3V3", "B", 0.4, (7.62, 22.86), (8.89, 21.59), (53.34, 21.59), (53.34, 40.64), (50.80, 40.64))
seg("RST", "B", S, (XB3, 30.48), (50.80, 38.10))
seg("IO2", "B", S, (17.78, 43.18), (19.05, 44.45), (78.80, 44.45), (82.75, 40.50))
seg("IO3", "B", S, (17.78, 40.64), (19.05, 41.91), (80.00, 41.91), (80.00, 21.25), (82.75, 18.50))


# ---------- ΕΛΕΓΧΟΙ ----------
def d_pt_seg(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)

def cross(a, b, c, d):
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0

def d_seg_seg(a, b, c, d):
    if cross(a, b, c, d): return 0.0
    return min(d_pt_seg(a, c, d), d_pt_seg(b, c, d), d_pt_seg(c, a, b), d_pt_seg(d, a, b))

def check():
    errs, worst = [], 99
    pieces = [(n, l, w, p[i], p[i + 1]) for n, l, w, p in segs for i in range(len(p) - 1)]
    for i, (n1, l1, w1, a, b) in enumerate(pieces):
        for n2, l2, w2, c, d in pieces[i + 1:]:
            if n1 == n2 or l1 != l2: continue
            g = d_seg_seg(a, b, c, d) - w1 / 2 - w2 / 2; worst = min(worst, g)
            if g < CLEAR: errs.append(f"γραμμή {n1} – γραμμή {n2} ({l1}): {g:.2f} mm")
        for x, y, dia, pn, ref in pads:                       # τα pads είναι διαμπερή: υπάρχουν και στις δύο στρώσεις
            if pn == n1: continue
            if ref.startswith("SW"):                          # μακρόστενο pad 4.4 x 2.2 mm
                g = d_seg_seg(a, b, (x - SWL, y), (x + SWL, y)) - w1 / 2 - dia / 2
            else:
                g = d_pt_seg((x, y), a, b) - w1 / 2 - dia / 2
            worst = min(worst, g)
            if g < CLEAR: errs.append(f"γραμμή {n1} ({l1}) – pad {ref} {pn} στο ({x},{y}): {g:.2f} mm")
        for hx_, hy_ in HOLES:
            g = d_pt_seg((hx_, hy_), a, b) - w1 / 2 - 1.6
            if g < 0.5: errs.append(f"γραμμή {n1} – τρύπα στήριξης: {g:.2f} mm")
    for i, (x1, y1, d1, n1, r1) in enumerate(pads):
        for x2, y2, d2, n2, r2 in pads[i + 1:]:
            e1 = SWL if r1.startswith("SW") else 0; e2 = SWL if r2.startswith("SW") else 0
            g = d_seg_seg((x1 - e1, y1), (x1 + e1, y1), (x2 - e2, y2), (x2 + e2, y2)) - d1 / 2 - d2 / 2
            if g < CLEAR: errs.append(f"pad {r1} – pad {r2}: {g:.2f} mm")
    # συνδεσιμότητα: κάθε δίκτυο (εκτός GND = επίπεδο χαλκού) πρέπει να ενώνει όλα τα pads του
    nets = {}
    for x, y, dia, n, ref in pads:
        if not n.startswith("nc"): nets.setdefault(n, []).append((x, y))
    for n, pts in nets.items():
        if n == "GND" or len(pts) < 2: continue
        nodes = list(pts); edges = []
        for sn, l, w, p in segs:
            if sn == n: nodes += p; edges += [(p[i], p[i + 1]) for i in range(len(p) - 1)]
        par = {q: q for q in nodes}
        def find(q):
            while par[q] != q: q = par[q]
            return q
        for a, b in edges: par[find(a)] = find(b)
        for q in nodes:                                          # σημείο πάνω σε γραμμή του ίδιου δικτύου = ενωμένο
            for a, b in edges:
                if d_pt_seg(q, a, b) < 0.01: par[find(q)] = find(a)
        if len({find(q) for q in pts}) != 1: errs.append(f"το δίκτυο {n} ΔΕΝ ενώνει όλα τα pads του")
    return errs, worst, nets


# ---------- ΕΙΚΟΝΑ ----------
K, MX, MY = 11.0, 60, 140            # pixel ανά mm, περιθώρια
def X(x): return MX + x * K
def Y(y): return MY + (H - y) * K

def render(with_parts):
    o = []
    A = o.append
    CW, CH = int(MX * 2 + W * K), int(MY + H * K + 150)
    A(f'<svg viewBox="0 0 {CW} {CH}" width="{CW}" height="{CH}" xmlns="http://www.w3.org/2000/svg" style="font-family:Helvetica,Arial,sans-serif">')
    A(f'<rect width="{CW}" height="{CH}" fill="#ffffff"/>')
    title = "Πλακέτα-βάση LoRa + Zigbee: " + ("με τα εξαρτήματα πάνω της" if with_parts else "χαλκός και τρύπες (όψη από πάνω)")
    A(f'<text x="{MX}" y="34" font-size="19" font-weight="700" fill="#1f2933">{title}</text>')
    A(f'<text x="{MX}" y="54" font-size="11.5" fill="#52606d">{W:.0f} × {H:.0f} mm · 2 στρώσεις · ίδιο PCB για Node A και Node B · πρόχειρο σχέδιο, θέλει DRC στο Fusion πριν την κατασκευή</text>')
    A(f'<rect x="{X(0)}" y="{Y(H)}" width="{W*K}" height="{H*K}" rx="{2.5*K}" fill="#1d6b3c" stroke="#0f3d22" stroke-width="2"/>')
    def poly(p, col, w, op=1.0, dash=""):
        d = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in p)
        A(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="{max(w*K,2.2):.1f}" stroke-linejoin="round" stroke-linecap="round" opacity="{op}" {dash}/>')
    for n, l, w, p in segs:
        if l == "B": poly(p, "#74b9ff", w, 0.85, 'stroke-dasharray="7 4"')
    for n, l, w, p in segs:
        if l == "T": poly(p, "#f6c453", w)
    for hx_, hy_ in HOLES:
        A(f'<circle cx="{X(hx_)}" cy="{Y(hy_)}" r="{1.6*K}" fill="#ffffff" stroke="#c9c9c9" stroke-width="2"/>')
    for x, y, dia, n, ref in pads:
        if ref.startswith("SW"):
            A(f'<rect x="{X(x-SWL-dia/2):.1f}" y="{Y(y+dia/2):.1f}" width="{(2*SWL+dia)*K:.1f}" height="{dia*K:.1f}" rx="{dia/2*K:.1f}" fill="#e1b12c" stroke="#7d6608" stroke-width="1"/>')
        else:
            A(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{dia/2*K:.1f}" fill="#e1b12c" stroke="#7d6608" stroke-width="1"/>')
        A(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{(0.4 if dia < 1.6 else 0.5)*K:.1f}" fill="#1a1a1a"/>')
    def silk_rect(x0, y0, x1, y1, dash=False, fill="none", op=1.0, stroke="#ffffff"):
        da = 'stroke-dasharray="6 4"' if dash else ""
        A(f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{(x1-x0)*K:.1f}" height="{(y1-y0)*K:.1f}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="1.4" {da}/>')
    def t(x, y, s, size=9, anchor="middle", col="#ffffff", weight=400):
        halo = 'stroke="#1d6b3c" stroke-width="3" paint-order="stroke" stroke-linejoin="round"' if col == "#ffffff" and not with_parts else ""
        A(f'<text x="{X(x):.1f}" y="{Y(y)+size*0.35:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{col}" font-weight="{weight}" {halo}>{s}</text>')
    if with_parts:
        silk_rect(16.51, 1.575, 41.91, 49.835, fill="#111111", op=0.88, stroke="#000")
        silk_rect(22.61, 38.6, 35.81, 55.2, fill="#d9dcdf", op=0.95, stroke="#8f959b")
        silk_rect(22.61, 49.835, 35.81, 55.2, fill="#22313f", op=0.95, stroke="#8f959b")
        t(29.21, 52.6, "κεραία", 9, col="#f1c40f", weight=700); t(29.21, 44.5, "ESP32-C6", 10, col="#333", weight=700); t(29.21, 42.2, "MINI-1", 9, col="#333")
        t(29.21, 26, "ESP32-C6-DevKitM-1", 11, weight=700); t(29.21, 23.3, "σε θηλυκά headers 2 × 15", 9, col="#cccccc")
        for cx in (23.4, 35.0): silk_rect(cx - 4.5, 0.3, cx + 4.5, 7.4, fill="#c8ccd0", op=0.95, stroke="#8f959b")
        t(23.4, 4, "UART", 8, col="#333"); t(35.0, 4, "USB", 8, col="#333")
        for k in range(15):
            pass
        silk_rect(49.65, 26.6, 77.35, 47.1, fill="#1e4fa3", op=0.9, stroke="#12326b")
        silk_rect(57.5, 31.0, 69.5, 43.0, fill="#d9dcdf", op=0.95, stroke="#8f959b"); t(63.5, 37.8, "Ra-02", 11, col="#333", weight=700); t(63.5, 35.3, "433 MHz", 8.5, col="#333")
        for r in range(8):
            y = 45.72 - 2.54 * r; t(52.5, y, RLN[r], 6.5, "start", weight=700); t(74.5, y, RRN[r], 6.5, "end", weight=700)
        for ref, (cx, cy, net) in SW.items():
            silk_rect(cx - 6, cy - 6, cx + 6, cy + 6, fill="#2d3436", op=0.95, stroke="#000")
            A(f'<circle cx="{X(cx)}" cy="{Y(cy)}" r="{4.6*K}" fill="#f1c40f" stroke="#b7950b" stroke-width="2"/>')
        A(f'<circle cx="{X(72.39)}" cy="{Y(16.51)}" r="{2.9*K}" fill="#f5f6fa" fill-opacity="0.92" stroke="#636e72" stroke-width="1.5"/>')
        for y in (20.32, 16.51, 12.70): silk_rect(59.6, y - 1.15, 64.9, y + 1.15, fill="#e8d2a6", op=1, stroke="#a17f4a")
        A(f'<circle cx="{X(48.26)}" cy="{Y(20.32)}" r="{2.5*K}" fill="#2d3436" fill-opacity="0.9" stroke="#000"/>')
        silk_rect(52.6, 30.8, 56.6, 32.7, fill="#e67e22", op=1, stroke="#a04000")
        for ref, y, net in PORTS[:6]: silk_rect(3.8, y - 1.27, 11.45, y + 1.27, fill="#2d3436", op=0.55, stroke="#000")
        silk_rect(49.5, 11.4, 57.2, 16.5, fill="#2d3436", op=0.45, stroke="#000")
    else:
        silk_rect(16.51, 1.575, 41.91, 49.835, dash=True); silk_rect(22.61, 49.835, 35.81, 55.2, dash=True, stroke="#888")
        t(29.21, 52.6, "κεραία (προεξέχει)", 8.5, col="#555"); t(29.21, 28.5, "U1", 12, weight=700); t(29.21, 25.8, "ESP32-C6-DevKitM-1", 9)
        t(29.21, 3.2, "USB", 9)
        silk_rect(49.65, 26.6, 77.35, 47.1, dash=True); t(63.5, 29.2, "U2  Ra-02", 10, weight=700)
        for ref, (cx, cy, net) in SW.items(): silk_rect(cx - 6, cy - 6, cx + 6, cy + 6)
        A(f'<circle cx="{X(72.39)}" cy="{Y(16.51)}" r="{2.9*K}" fill="none" stroke="#ffffff" stroke-width="1.4"/>')
        for y in (20.32, 16.51, 12.70): silk_rect(59.6, y - 1.15, 64.9, y + 1.15)
        for k in range(15):
            pass
        for r in range(8):
            y = 45.72 - 2.54 * r; t(52.4, y, RLN[r], 6.2, "start"); t(74.6, y, RRN[r], 6.2, "end")
    for ref, y, net in PORTS: t(2.3, y + 1.2, ref, 8.5, weight=700)
    for k in range(15):                                   # ονόματα των pins του ESP32 δίπλα στις τρύπες breakout
        y = 48.26 - 2.54 * k
        t(XB1 - 1.1, y, J1N[k], 6.4, "end", weight=700); t(XB3 + 1.1, y, J3N[k], 6.4, "start", weight=700)
    t(14.6, 2.0, "5V", 7, "start", weight=700); t(9.8, 2.0, "GND", 7, "end", weight=700); t(12.0, 5.6, "J_PWR", 7, weight=700)
    t(53.34, 10.2, "JP1", 8, weight=700); t(62.2, 22.6, "R1", 7.5); t(62.2, 18.8, "R2", 7.5); t(62.2, 10.6, "R3", 7.5)
    t(76.4, 16.51, "D1", 8.5, "start", weight=700); t(76.4, 14.3, "RGB", 7.5, "start")
    t(48.26, 16.6, "C1", 8, weight=700); t(57.6, 33.6, "C2", 8, "start", weight=700)
    t(89.0, 46.0, "SW1  κουμπί LoRa", 8.5, weight=700); t(89.0, 24.0, "SW2  κουμπί Zigbee", 8.5, weight=700)
    t(5.08, 49.0, "G", 6.5); t(7.62, 49.4, "V", 6.5); t(10.16, 49.0, "S", 6.5)
    # υπόμνημα
    ly = MY + H * K + 62
    items = [("#f6c453", "", "χαλκός πάνω στρώσης"), ("#74b9ff", "7 4", "χαλκός κάτω στρώσης (το υπόλοιπο κάτω = επίπεδο GND)")]
    x = MX
    for col, dash, lab in items:
        da = f'stroke-dasharray="{dash}"' if dash else ""
        A(f'<line x1="{x}" y1="{ly}" x2="{x+38}" y2="{ly}" stroke="{col}" stroke-width="5" stroke-linecap="round" {da}/>')
        A(f'<text x="{x+48}" y="{ly+4}" font-size="11" fill="#1f2933">{lab}</text>'); x += 250
    A(f'<circle cx="{MX+640}" cy="{ly}" r="8" fill="#e1b12c" stroke="#7d6608"/><circle cx="{MX+640}" cy="{ly}" r="3.6" fill="#1a1a1a"/><text x="{MX+656}" y="{ly+4}" font-size="11" fill="#1f2933">τρύπα με pad (διαμπερής)</text>')
    A(f'<circle cx="{MX+860}" cy="{ly}" r="9" fill="#fff" stroke="#c9c9c9" stroke-width="2"/><text x="{MX+876}" y="{ly+4}" font-size="11" fill="#1f2933">τρύπα στήριξης M3</text>')
    A(f'<text x="{MX}" y="{ly+34}" font-size="11" fill="#52606d">P2–P7: θέσεις αισθητήρων (S = σήμα, V = 3,3 V, G = GND), η καθεμία με δύο σειρές τρυπών: 2,54 mm και 2,0 mm. X1, X2: ελεύθερες θέσεις. Δίπλα στην DevKitM-1: όλα τα pins με το όνομά τους.</text>')
    A(f'<text x="{MX}" y="{ly+52}" font-size="11" fill="#52606d">Κουμπιά SW1 / SW2: μόνο στο Node A. RGB (D1, R1–R3, jumpers JP1): μόνο στο Node B.</text>')
    A("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    errs, worst, nets = check()
    print(f"pads: {len(pads)}  τμήματα γραμμών: {sum(len(p)-1 for *_, p in segs)}  δίκτυα: {len(nets)}")
    print(f"μικρότερη απόσταση χαλκού διαφορετικών δικτύων: {worst:.2f} mm (όριο {CLEAR})")
    print("ΣΦΑΛΜΑΤΑ:" if errs else "έλεγχος αποστάσεων και συνδέσεων: ΟΚ")
    for e in errs: print("  -", e)
    open(os.path.join(out, "pcb_carrier_chalkos.svg"), "w", encoding="utf-8").write(render(False))
    open(os.path.join(out, "pcb_carrier_me_exartimata.svg"), "w", encoding="utf-8").write(render(True))
