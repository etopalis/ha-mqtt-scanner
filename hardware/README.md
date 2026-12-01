# Hardware

## breadboard/

Εικόνες σύνδεσης σε breadboard, μία για κάθε κόμβο, σε PNG και SVG.

| Αρχείο | Τι δείχνει |
|---|---|
| `breadboard_node_a.png` | Node A: DevKitM-1, Ra-02, αισθητήρας φλόγας, ποτενσιόμετρο, αισθητήρας νερού, δύο κουμπιά |
| `breadboard_node_b.png` | Node B: DevKitM-1, Ra-02, τρία LED, RGB LED με αντιστάσεις 220 Ω |

Ξαναβγαίνουν με: `python3 src/make_breadboard.py .`

## pcb/

Πλακέτα-βάση 100 × 50 mm, 2 στρώσεις. Η ESP32-C6-DevKitM-1 και το Ra-02 κουμπώνουν σε θηλυκά pin headers. Το ίδιο PCB γίνεται Node A ή Node B.

| Αρχείο | Τι είναι |
|---|---|
| `carrier_lora_zigbee.brd` | Η πλακέτα, σε μορφή EAGLE / Fusion: εξαρτήματα τοποθετημένα και διαδρομές έτοιμες |
| `thesis_lora_zigbee.lbr` | Βιβλιοθήκη Fusion: DevKitM-1, Ra-02 breakout, κουμπί 12 × 12 |
| `schimatiko_carrier.pdf` | Σχηματικό, λίστα συνδέσεων, υλικά, διαστάσεις, κανόνες σχεδίασης |
| `pcb_carrier_me_exartimata.png` | Εικόνα της πλακέτας με τα εξαρτήματα |
| `pcb_carrier_chalkos.png` | Εικόνα με τον χαλκό και τις τρύπες |

Τι έχει η πλακέτα:
- **8 θέσεις αισθητήρων** (P2–P7 για τα GPIO 2–7, και X1, X2 ελεύθερες). Κάθε θέση έχει δύο σειρές τρυπών ενωμένες παράλληλα: 2,54 mm για pin header και 2,0 mm για βύσμα τύπου JST PH (Gravity). Σειρά pins: S (σήμα), V (3,3 V), G (GND).
- **Όλα τα pins του ESP32 βγαλμένα έξω** σε δεύτερη σειρά δίπλα στην DevKitM-1, με το όνομά τους τυπωμένο.
- **Δύο κουμπιά 12 × 12 mm** (SW1 στο GPIO 2, SW2 στο GPIO 3), προς GND. Μόνο για Node A, με `BTN_TO_GND 1` στον κώδικα.
- **RGB LED** με τρεις αντιστάσεις 220 Ω και jumpers (JP1). Μόνο για Node B.
- Δύο πυκνωτές αποσύζευξης δίπλα στο Ra-02.

**Πριν την κατασκευή:** άνοιξε το `.brd` στο Fusion, πάτα Ratsnest, τρέξε DRC με τους κανόνες του εργοστασίου, και τύπωσε σε κλίμακα 1:1 για να δοκιμάσεις ότι ταιριάζουν τα εξαρτήματα. Οι αποστάσεις των ποδιών του κουμπιού δεν έχουν μετρηθεί σε πραγματικό κουμπί.

Το σχέδιο περιγράφεται σε κώδικα, στο `src/`:

```
python3 src/make_pcb.py .                # έλεγχος αποστάσεων και συνδέσεων, και οι δύο εικόνες
python3 src/make_brd.py carrier_lora_zigbee.brd thesis_lora_zigbee.lbr carrier_lora_zigbee.brd
python3 src/make_schematic.py src/schematic.html
```

Το πρώτο όρισμα του `make_brd.py` είναι ένα υπάρχον αρχείο `.brd`, από το οποίο παίρνει μόνο την κεφαλίδα (τα layers).
