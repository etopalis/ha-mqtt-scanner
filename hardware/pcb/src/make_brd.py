# Βγάζει αρχείο πλακέτας EAGLE / Fusion (.brd) από το ίδιο σχέδιο που ζωγραφίζει το make_pcb.py.
# Χρήση: python3 make_brd.py <template.brd> <thesis_lora_zigbee.lbr> <έξοδος.brd>
#   template.brd: ένα υπάρχον αρχείο .brd, από το οποίο παίρνουμε μόνο την κεφαλίδα (ρυθμίσεις, layers).
import sys, re, math, os
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_pcb as D

tpl, lbr, out = sys.argv[1:4]
head = open(tpl, encoding="utf-8").read()
head = head[: head.index("<board>")]                       # <?xml ... <layers>...</layers>
lib = open(lbr, encoding="utf-8").read()
def pkg(name):
    i = lib.index(f'<package name="{name}"'); j = lib.index("</package>", i) + len("</package>")
    return lib[i:j]

w = lambda l, x1, y1, x2, y2, wd=0.127: f'<wire x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" width="{wd}" layer="{l}"/>'
box = lambda l, x0, y0, x1, y1: "\n".join([w(l, x0, y0, x1, y0), w(l, x1, y0, x1, y1), w(l, x1, y1, x0, y1), w(l, x0, y1, x0, y0)])
P = lambda n, x, y, extra="": f'<pad name="{n}" x="{x}" y="{y}" drill="1" diameter="1.7"{extra}/>'
SQ = ' shape="square"'
NV = lambda x, y: f'<text x="{x}" y="{y}" size="1" layer="25">&gt;NAME</text>'

packages = {
 "ESP32-C6-DEVKITM-1": pkg("ESP32-C6-DEVKITM-1"),
 "RA02_SX1278_BREAKOUT_25MM4": pkg("RA02_SX1278_BREAKOUT_25MM4"),
 "TACT_12X12_TH": pkg("TACT_12X12_TH"),
 "PORT_SVG_DUAL": '<package name="PORT_SVG_DUAL">\n<description>Sensor port, two rows wired in parallel: 2.54 mm row (pads 1-3) and 2.0 mm row (pads 4-6, JST PH / Gravity). S = signal, V = 3V3, G = GND</description>\n'
        + f'{P(1, 2.54, 0, SQ)}\n{P(2, 0, 0)}\n{P(3, -2.54, 0)}\n'
        + '<pad name="4" x="2.38" y="2.54" drill="0.8" diameter="1.5" shape="square"/>\n<pad name="5" x="0.38" y="2.54" drill="0.8" diameter="1.5"/>\n<pad name="6" x="-1.62" y="2.54" drill="0.8" diameter="1.5"/>\n'
        + f'{box(21, -3.81, -1.27, 3.81, 1.27)}\n{box(21, -2.75, 1.6, 3.5, 3.5)}\n</package>',
 "HDR_1X15": '<package name="HDR_1X15">\n<description>Breakout row 1x15, 2.54 mm, next to the DevKitM-1 header. Pad 1 at the top</description>\n'
        + "\n".join(P(k + 1, 0, round(17.78 - 2.54 * k, 2), SQ if k == 0 else "") for k in range(15)) + '\n</package>',
 "HDR_1X2": f'<package name="HDR_1X2">\n<description>Pin header 1x2, 2.54 mm</description>\n{P(1, 1.27, 0, SQ)}\n{P(2, -1.27, 0)}\n{box(21, -2.54, -1.27, 2.54, 1.27)}\n{NV(-2.5, -2.7)}\n</package>',
 "HDR_2X3": '<package name="HDR_2X3">\n<description>Pin header 2x3, 2.54 mm. Odd pads = inputs (bottom row), even pads = outputs (top row)</description>\n'
            + "\n".join(P(2 * i + 1, -2.54 + 2.54 * i, -1.27) + "\n" + P(2 * i + 2, -2.54 + 2.54 * i, 1.27) for i in range(3))
            + f'\n{box(21, -3.81, -2.54, 3.81, 2.54)}\n{NV(-3.8, -3.9)}\n</package>',
 "RES_7MM62": f'<package name="RES_7MM62">\n<description>Axial resistor, 7.62 mm pitch</description>\n{P(1, -3.81, 0)}\n{P(2, 3.81, 0)}\n{box(21, -2.6, -1.15, 2.6, 1.15)}\n{NV(-2.5, 1.5)}\n</package>',
 "LED_RGB_5MM": f'<package name="LED_RGB_5MM">\n<description>RGB LED 5 mm, 4 leads in line, 2.54 mm. Pad 1 = R, 2 = common cathode, 3 = G, 4 = B</description>\n{P(1, 0, 3.81, SQ)}\n{P(2, 0, 1.27)}\n{P(3, 0, -1.27)}\n{P(4, 0, -3.81)}\n<circle x="0" y="0" radius="2.9" width="0.127" layer="21"/>\n{NV(3.3, -0.5)}\n</package>',
 "CAP_2MM54_V": f'<package name="CAP_2MM54_V">\n<description>Radial capacitor, 2.54 mm pitch. Pad 1 = +</description>\n{P(1, 0, 1.27, SQ)}\n{P(2, 0, -1.27)}\n<circle x="0" y="0" radius="2.5" width="0.127" layer="21"/>\n{NV(-5.6, -0.5)}\n</package>',
 "CAP_2MM54_H": f'<package name="CAP_2MM54_H">\n<description>Ceramic capacitor, 2.54 mm pitch</description>\n{P(1, -1.27, 0)}\n{P(2, 1.27, 0)}\n{box(21, -2.1, -0.95, 2.1, 0.95)}\n{NV(2.6, 0.9)}\n</package>',
}
# (όνομα, package, τιμή, x, y)
elements = [("U1", "ESP32-C6-DEVKITM-1", "ESP32-C6-DevKitM-1", 29.21, 30.48), ("U2", "RA02_SX1278_BREAKOUT_25MM4", "Ra-02", 63.5, 36.83)]
elements += [(ref, "PORT_SVG_DUAL", net, 7.62, y) for ref, y, net in D.PORTS]
elements += [("J1B", "HDR_1X15", "J1", D.XB1, 30.48), ("J3B", "HDR_1X15", "J3", D.XB3, 30.48)]
elements += [("J_PWR", "HDR_1X2", "5V", 12.07, 3.81), ("JP1", "HDR_2X3", "RGB", 53.34, 13.97),
             ("R1", "RES_7MM62", "220", 62.23, 20.32), ("R2", "RES_7MM62", "220", 62.23, 16.51), ("R3", "RES_7MM62", "220", 62.23, 12.70),
             ("D1", "LED_RGB_5MM", "RGB", 72.39, 16.51), ("C1", "CAP_2MM54_V", "10u", 48.26, 20.32), ("C2", "CAP_2MM54_H", "100n", 54.61, 31.75)]
elements += [(ref, "TACT_12X12_TH", "12x12", cx, cy) for ref, (cx, cy, net) in D.SW.items()]

# ---- αντιστοίχιση: κάθε pad κάθε εξαρτήματος πρέπει να πέφτει ΑΚΡΙΒΩΣ πάνω σε ένα pad του σχεδίου
design = {(round(x, 2), round(y, 2)): (net, ref) for x, y, dia, net, ref in D.pads}
used, nets = set(), {}
for name, pk, val, ex, ey in elements:
    for m in re.finditer(r'<pad name="([^"]+)" x="([-\d.]+)" y="([-\d.]+)"', packages[pk]):
        key = (round(ex + float(m.group(2)), 2), round(ey + float(m.group(3)), 2))
        assert key in design, f"{name}.{m.group(1)} στο {key}: δεν υπάρχει στο σχέδιο"
        net, ref = design[key]
        assert ref == name, f"{name}.{m.group(1)}: το σχέδιο λέει {ref}"
        assert key not in used; used.add(key)
        if not net.startswith("nc"): nets.setdefault(net, []).append((name, m.group(1)))
assert used == set(design), f"pads του σχεδίου χωρίς εξάρτημα: {set(design) - used}"

o = [head, "<board>", "<plain>", box(20, 0, 0, D.W, D.H).replace('width="0.127"', 'width="0"')]
o += [f'<hole x="{x}" y="{y}" drill="3.2"/>' for x, y in D.HOLES]
T = lambda x, y, s, size=1.0: f'<text x="{x}" y="{y}" size="{size}" layer="21" font="vector" ratio="12">{s}</text>'
o += [T(0.8, y + 0.8, ref) for ref, y, net in D.PORTS]
for k in range(15):                                        # ονόματα των pins του ESP32 δίπλα στις τρύπες breakout
    y = round(48.26 - 2.54 * k - 0.45, 2)
    o.append(f'<text x="{D.XB1 - 1.1}" y="{y}" size="0.9" layer="21" font="vector" ratio="14" align="bottom-right">{D.J1N[k]}</text>')
    o.append(f'<text x="{D.XB3 + 1.1}" y="{y}" size="0.9" layer="21" font="vector" ratio="14">{D.J3N[k]}</text>')
o += [T(14.4, 1.4, "5V", 0.9), T(7.6, 1.4, "GND", 0.9)]
o += [T(83.0, 45.2, "SW1 LoRa"), T(83.0, 23.2, "SW2 Zigbee"), T(4.6, 48.9, "G", 0.8), T(7.2, 48.9, "V", 0.8), T(9.7, 48.9, "S", 0.8), T(43.0, 2.0, "LoRa + Zigbee carrier v1", 1.2), T(43.0, 4.2, "Node A / Node B", 1.0)]
o += ["</plain>", "<libraries>", '<library name="thesis_carrier">', "<description>Carrier board for ESP32-C6-DevKitM-1 + Ra-02</description>", "<packages>"]
o += list(packages.values())
o += ["</packages>", "</library>", "</libraries>", "<attributes>", "</attributes>", "<variantdefs>", "</variantdefs>",
      "<classes>", '<class number="0" name="default" width="0" drill="0"/>', "</classes>",
      '<designrules name="thesis_carrier">', '<param name="mdWireWire" value="0.2mm"/>', '<param name="mdWirePad" value="0.2mm"/>', '<param name="mdWireVia" value="0.2mm"/>',
      '<param name="mdPadPad" value="0.2mm"/>', '<param name="mdCopperDimension" value="0.4mm"/>', '<param name="msWidth" value="0.2mm"/>', '<param name="msDrill" value="0.3mm"/>',
      "</designrules>", "<autorouter>", "</autorouter>", "<elements>"]
o += [f'<element name="{n}" library="thesis_carrier" package="{pk}" value="{val}" x="{x}" y="{y}"/>' for n, pk, val, x, y in elements]
o += ["</elements>", "<signals>"]
for net in sorted(nets):
    name = net.replace("+", "") if net != "+3V3" else "3V3"
    name = {"+5V": "5V"}.get(net, name)
    o.append(f'<signal name="{name}">')
    o += [f'<contactref element="{e}" pad="{p}"/>' for e, p in nets[net]]
    for sn, layer, wd, pts in D.segs:
        if sn == net:
            o += [w(1 if layer == "T" else 16, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], wd) for i in range(len(pts) - 1)]
    if net == "GND":                                           # επίπεδο γείωσης σε όλη την κάτω στρώση
        o.append('<polygon width="0.3" layer="16" isolate="0.3" thermals="yes">')
        o += [f'<vertex x="{x}" y="{y}"/>' for x, y in ((0.5, 0.5), (D.W - 0.5, 0.5), (D.W - 0.5, D.H - 0.5), (0.5, D.H - 0.5))]
        o.append("</polygon>")
    o.append("</signal>")
o += ["</signals>", "</board>", "</drawing>", "</eagle>"]
txt = "\n".join(o) + "\n"

# ---- επαλήθευση του αρχείου που γράψαμε
r = ET.fromstring(txt)
pk_pads = {p.get("name"): {q.get("name"): (float(q.get("x")), float(q.get("y"))) for q in p.findall("pad")} for p in r.iter("package")}
el = {e.get("name"): (e.get("package"), float(e.get("x")), float(e.get("y"))) for e in r.iter("element")}
nwire = 0
for sg in r.iter("signal"):
    pts = []
    for c in sg.findall("contactref"):
        pk_, ex, ey = el[c.get("element")]; lx, ly = pk_pads[pk_][c.get("pad")]; pts.append((round(ex + lx, 2), round(ey + ly, 2)))
    ends = []
    for wi in sg.findall("wire"):
        nwire += 1; ends += [(float(wi.get("x1")), float(wi.get("y1"))), (float(wi.get("x2")), float(wi.get("y2")))]
    if sg.get("name") != "GND":
        for p in pts:                                          # κάθε pad σήματος πρέπει να αγγίζει άκρο γραμμής του
            assert any(math.hypot(p[0] - e[0], p[1] - e[1]) < 0.01 for e in ends) or any(
                D.d_pt_seg(p, ends[i], ends[i + 1]) < 0.01 for i in range(0, len(ends), 2)), f"{sg.get('name')}: pad {p} χωρίς γραμμή"
open(out, "w", encoding="utf-8").write(txt)
print(f"εξαρτήματα: {len(el)}  packages: {len(pk_pads)}  σήματα: {len(list(r.iter('signal')))}  γραμμές: {nwire}  pads: {len(used)}")
print("επαλήθευση: κάθε pad στη θέση του σχεδίου και κάθε σήμα ενωμένο με τις γραμμές του: ΟΚ")
print("γράφτηκε:", out)
