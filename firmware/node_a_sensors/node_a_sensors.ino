// =====================================================================
//  NODE A  (ESP32-C6 #1) — Κόμβος αισθητήρων / χειριστηρίων
// =====================================================================
//
//  ΤΙ ΚΑΝΕΙ ΑΥΤΟΣ Ο ΚΟΜΒΟΣ
//  -----------------------
//  Διαβάζει αισθητήρες και κουμπιά και τα στέλνει στο Node B με ΔΥΟ
//  διαφορετικά ασύρματα πρωτόκολλα:
//
//    LoRa (SX1278, 433 MHz) — μεγάλη εμβέλεια, λίγα δεδομένα
//      • Αισθητήρας νερού  -> στέλνεται κάθε 5 δευτερόλεπτα
//      • Κουμπί "LoRa"     -> στέλνει εντολή, το Node B αλλάζει το LED_LORA
//
//    Zigbee (IEEE 802.15.4, 2.4 GHz, ενσωματωμένο στο ESP32-C6)
//      • Flame sensor      -> ανάβει / σβήνει το "alarm φλόγας" στο Node B
//      • Κουμπί "Zigbee"   -> αλλάζει (toggle) το LED_ZB στο Node B
//      • Ποτενσιόμετρο     -> αλλάζει το χρώμα του RGB LED στο Node B
//
//  ΡΟΛΟΣ ΣΤΟ ZIGBEE: COORDINATOR
//  -----------------------------
//  Κάθε δίκτυο Zigbee χρειάζεται έναν Coordinator που το δημιουργεί.
//  Εδώ είναι ο Node A. Το Node B μπαίνει στο δίκτυο ως End Device.
//  Ο Node A δεν χρησιμοποιεί WiFi, άρα το ράδιο 2.4 GHz είναι
//  αποκλειστικά για το Zigbee (πιο σταθερό).
//
//  ΡΥΘΜΙΣΕΙΣ ARDUINO IDE  (Tools)
//  ------------------------------
//    Board:        ESP32C6 Dev Module
//    Zigbee mode:  Zigbee ZCZR (coordinator/router)
//    Partition:    Zigbee ZCZR 4MB with spiffs
//    Την 1η φορά:  Erase All Flash Before Sketch Upload = Enabled
//
//  ΒΙΒΛΙΟΘΗΚΕΣ
//  -----------
//    LoRa  (Sandeep Mistry)  — από τον Library Manager
//    Zigbee                  — έρχεται μαζί με το ESP32 core 3.x
// =====================================================================

// Αν ξεχάσεις να διαλέξεις "Zigbee ZCZR" στο Tools, η μεταγλώττιση
// σταματάει εδώ με καθαρό μήνυμα αντί για ακατανόητα λάθη αργότερα.
#ifndef ZIGBEE_MODE_ZCZR
#error "Tools -> Zigbee mode -> Zigbee ZCZR (coordinator/router)"
#endif

#include <SPI.h>      // Το SX1278 μιλάει με το ESP μέσω SPI
#include <LoRa.h>     // Driver για SX127x
#include "Zigbee.h"   // Zigbee stack της Espressif (Arduino wrapper)

// ---------------------------------------------------------------------
//  PINS: SX1278 LoRa  (ίδια ακριβώς και στο Node B)
//  Στα GPIO 18-23 ώστε τα GPIO 0-6 (τα μόνα με ADC στο C6) να μείνουν
//  ελεύθερα για τους αναλογικούς αισθητήρες Gravity.
// ---------------------------------------------------------------------
#define LORA_SCK  21     // SPI clock
#define LORA_MISO 22     // SPI: δεδομένα από SX1278 προς ESP
#define LORA_MOSI 23     // SPI: δεδομένα από ESP προς SX1278
#define LORA_NSS  18     // Chip select (επιλογή του SX1278 στο SPI)
#define LORA_RST  19     // Reset του SX1278
#define LORA_DIO0 20     // Interrupt: "τελείωσε η αποστολή / ήρθε πακέτο"
#define LORA_FREQ  433E6  // Συχνότητα: το SX1278 δουλεύει στα 433 MHz

// ---------------------------------------------------------------------
//  PINS: αισθητήρες και κουμπιά — DFRobot Gravity (καλώδιο 3 ποδιών)
// ---------------------------------------------------------------------
//  Χρώματα καλωδίου Gravity:  κόκκινο = VCC (3V3),  μαύρο = GND,
//                             πράσινο/μπλε = σήμα (A ή D)
//  Στο ESP32-C6 ADC έχουν ΜΟΝΟ τα GPIO 0-6, γι' αυτό οι 3 αναλογικοί
//  αισθητήρες είναι στα 4, 5, 6.
#define WATER_PIN  4    // Gravity Analog Water Sensor           (A)
#define POT_PIN    5    // Gravity Analog Rotation Potentiometer (A)
#define FLAME_PIN  6    // Gravity Analog Flame Sensor           (A)
#define BTN_LORA   2    // Gravity Digital Push Button           (D)
#define BTN_ZB     3    // Gravity Digital Push Button           (D)

// ΕΙΔΟΣ ΚΟΥΜΠΙΩΝ
//   0 = Gravity Digital Push Button (breadboard). Έχει δική του αντίσταση
//       pull-down πάνω στο πλακάκι: ελεύθερο = LOW, πατημένο = HIGH.
//   1 = απλό κουμπί προς GND, όπως τα SW1 / SW2 πάνω στο PCB. Χρησιμοποιούμε
//       την εσωτερική αντίσταση pull-up του ESP32: ελεύθερο = HIGH,
//       πατημένο = LOW. Δεν χρειάζεται καμία εξωτερική αντίσταση.
#define BTN_TO_GND   0
#if BTN_TO_GND
  #define BTN_PRESSED  LOW
  #define BTN_MODE     INPUT_PULLUP
#else
  #define BTN_PRESSED  HIGH
  #define BTN_MODE     INPUT
#endif

// Ο Gravity flame sensor είναι ΑΝΑΛΟΓΙΚΟΣ: όσο πιο κοντά η φλόγα,
// τόσο μεγαλύτερη η τιμή (0-4095). Πάνω από το όριο = "φωτιά".
// Βαθμονόμηση: δες στο Serial Monitor τις γραμμές "[FLAME] raw=..."
// χωρίς φλόγα και με αναπτήρα σε ~20 cm, και βάλε το όριο ανάμεσα.
#define FLAME_THRESHOLD    1500
#define FLAME_HYSTERESIS   150    // για να μην "τρεμοπαίζει" γύρω από το όριο
#define FLAME_HIGH_IS_FIRE true   // false αν το δικό σου δίνει μικρότερη τιμή με φλόγα

// ---------------------------------------------------------------------
//  ZIGBEE ENDPOINTS
// ---------------------------------------------------------------------
//  Ένα "endpoint" είναι σαν μια ξεχωριστή "συσκευή" μέσα στη συσκευή.
//  Το Node B έχει 3 endpoints (3 "λάμπες"), και ο Node A στέλνει
//  εντολές σε καθένα ξεχωριστά. Οι αριθμοί πρέπει να ταιριάζουν
//  ΑΚΡΙΒΩΣ με αυτούς στο node_b_gateway.ino.
#define EP_SWITCH     5   // Το endpoint του Node A (ο "διακόπτης")
#define EP_B_RGB      10  // Node B: RGB LED          (Color Dimmable Light)
#define EP_B_LED_ZB   11  // Node B: LED κουμπιού      (On/Off Light)
#define EP_B_FLAME    12  // Node B: alarm φλόγας      (On/Off Light)

// Ο Node A είναι ένας "Color Dimmer Switch": μπορεί να στέλνει
// on / off / toggle / χρώμα / φωτεινότητα σε λάμπες Zigbee.
ZigbeeColorDimmerSwitch zbSwitch(EP_SWITCH);

// Η σύντομη (16-bit) διεύθυνση δικτύου του Node B. Την ξέρουμε μόνο
// αφού ο Node B μπει στο δίκτυο και γίνει "bind". Μέχρι τότε = 0xFFFF.
uint16_t nodeB_addr = 0xFFFF;

// ---------------------------------------------------------------------
//  ΚΟΥΜΠΙΑ ΜΕ DEBOUNCE
// ---------------------------------------------------------------------
//  Ένα μηχανικό κουμπί "αναπηδάει" για λίγα ms όταν το πατάς, και
//  χωρίς προστασία θα μετρούσε πολλά πατήματα. Αυτή η μικρή δομή
//  αγνοεί αλλαγές που γίνονται σε λιγότερο από 40 ms και επιστρέφει
//  true ΜΟΝΟ τη στιγμή που το κουμπί πατιέται (όχι όσο κρατιέται).
struct Button {
  uint8_t  pin;
  bool     last = !BTN_PRESSED;   // κατάσταση "ελεύθερο"
  uint32_t t    = 0;      // Πότε άλλαξε τελευταία φορά

  Button(uint8_t p) : pin(p) {}

  bool pressed() {
    bool now   = digitalRead(pin);
    bool fired = false;
    if (now != last && millis() - t > 40) {
      t = millis();
      if (now == BTN_PRESSED) fired = true;   // μόλις πατήθηκε
      last = now;
    }
    return fired;
  }
};

Button btnLora(BTN_LORA);
Button btnZb(BTN_ZB);

// ---------------------------------------------------------------------
//  Αποστολή ενός μηνύματος (κείμενο JSON) μέσω LoRa
// ---------------------------------------------------------------------
//  Το LoRa στέλνει "πακέτα". beginPacket() ανοίγει ένα, print() γράφει
//  τα δεδομένα, endPacket() το εκπέμπει.
//
//  ΠΡΟΣΟΧΗ: το απλό endPacket() περιμένει ΓΙΑ ΠΑΝΤΑ μέχρι το SX1278 να
//  πει "τελείωσα". Αν το module έχει πρόβλημα (κεραία, τροφοδοσία,
//  καλώδιο), όλη η πλακέτα κολλάει — και μαζί της το Zigbee.
//  Γι' αυτό στέλνουμε ASYNC (endPacket(true)): η αποστολή γίνεται στο
//  παρασκήνιο και εδώ απλώς ελέγχουμε αν η προηγούμενη τελείωσε.
//  Αν μια αποστολή δεν τελειώσει σε 3 s, γράφουμε προειδοποίηση και
//  ξαναβάζουμε το SX1278 σε αναμονή (idle) για να συνεχίσει.
// Πότε ξεκίνησε η τελευταία εκπομπή LoRa. Το χρησιμοποιεί το
// ποτενσιόμετρο: όσο εκπέμπει το SX1278 τραβάει ~100 mA, η τάση 3V3
// πέφτει λίγο και οι αναλογικές μετρήσεις "πηδάνε".
uint32_t loraTxAt = 0;

bool sendLoRa(const char* msg) {
  static uint32_t txStart = 0;

  // beginPacket() επιστρέφει 0 όσο η προηγούμενη αποστολή δεν έχει τελειώσει
  if (!LoRa.beginPacket()) {
    if (millis() - txStart < 3000) {
      Serial.println("[LoRa] απασχολημένο, το μήνυμα παραλείπεται");
      return false;
    }
    Serial.println("[LoRa] ΠΡΟΒΛΗΜΑ: το SX1278 δεν ολοκλήρωσε την αποστολή σε 3 s.");
    Serial.println("        Έλεγξε κεραία, τροφοδοσία 3.3V και GND του SX1278.");
    LoRa.idle();   // σταματάμε την κολλημένη αποστολή
    if (!LoRa.beginPacket()) return false;
  }
  LoRa.print(msg);
  LoRa.endPacket(true);
  loraTxAt = millis();   // async: ΔΕΝ περιμένει, το loop συνεχίζει
  txStart = millis();

  Serial.printf("[LoRa TX] %s\n", msg);
  return true;
}

// ---------------------------------------------------------------------
//  Μετατροπή "απόχρωσης" (hue 0-255) σε χρώμα R,G,B
// ---------------------------------------------------------------------
//  Όσο γυρνάς το ποτενσιόμετρο, η απόχρωση πάει γύρω-γύρω από τον
//  χρωματικό τροχό: κόκκινο -> κίτρινο -> πράσινο -> κυανό -> μπλε ->
//  μωβ -> πάλι κόκκινο. Ο τροχός χωρίζεται σε 6 κομμάτια των ~43.
void hueToRgb(uint8_t hue, uint8_t &r, uint8_t &g, uint8_t &b) {
  uint8_t region = hue / 43;                 // σε ποιο από τα 6 κομμάτια είμαστε
  uint8_t rem    = (hue - region * 43) * 6;  // πόσο μέσα στο κομμάτι (0-255)
  uint8_t q = 255 - rem;                     // φθίνουσα τιμή
  uint8_t t = rem;                           // αύξουσα τιμή
  switch (region) {
    case 0:  r = 255; g = t;   b = 0;   break;  // κόκκινο  -> κίτρινο
    case 1:  r = q;   g = 255; b = 0;   break;  // κίτρινο  -> πράσινο
    case 2:  r = 0;   g = 255; b = t;   break;  // πράσινο  -> κυανό
    case 3:  r = 0;   g = q;   b = 255; break;  // κυανό    -> μπλε
    case 4:  r = t;   g = 0;   b = 255; break;  // μπλε     -> μωβ
    default: r = 255; g = 0;   b = q;   break;  // μωβ      -> κόκκινο
  }
}

// ---------------------------------------------------------------------
//  Είναι έτοιμο το Zigbee; (έχει συνδεθεί το Node B;)
// ---------------------------------------------------------------------
//  Όταν το Node B μπει στο δίκτυο, ο Node A ψάχνει αυτόματα για
//  "χρωματιστές λάμπες" και κάνει bind με το RGB endpoint (10).
//  Από εκεί παίρνουμε τη διεύθυνση του Node B και μετά στέλνουμε
//  εντολές απευθείας και στα άλλα του endpoints (11, 12).
// Έγκυρη "μονή" διεύθυνση; Οι τιμές 0xFFF8-0xFFFF είναι broadcast
// (= "σε όλους"), και το 0x0000 είναι ο ίδιος ο Coordinator.
static bool validAddr(uint16_t a) { return a != 0x0000 && a < 0xFFF8; }

// Ψάχνει τη διεύθυνση του Node B στον πίνακα γειτόνων (neighbor table)
// του Coordinator. Το Node B είναι End Device και "παιδί" του Node A,
// οπότε εμφανίζεται εκεί με τη σωστή short address του.
static uint16_t findChildAddr() {
  uint16_t found = 0xFFFF;
  esp_zb_nwk_info_iterator_t it = ESP_ZB_NWK_INFO_ITERATOR_INIT;
  esp_zb_nwk_neighbor_info_t nb;
  esp_zb_lock_acquire(portMAX_DELAY);       // η στοίβα Zigbee τρέχει σε άλλο task
  while (esp_zb_nwk_get_next_neighbor(&it, &nb) == ESP_OK) {
    // Μόνο "παιδιά" του Coordinator (το Node B είναι End Device = παιδί)
    if (nb.relationship == ESP_ZB_NWK_RELATIONSHIP_CHILD && validAddr(nb.short_addr)) {
      found = nb.short_addr;
      break;
    }
  }
  esp_zb_lock_release();
  return found;
}

bool zigbeeReady() {
  if (validAddr(nodeB_addr)) return true;   // ήδη το ξέρουμε
  if (!zbSwitch.bound())     return false;  // δεν έχει γίνει bind ακόμα

  // ΠΡΟΣΟΧΗ: η βιβλιοθήκη μερικές φορές γράφει 0xFFFF στη λίστα
  // bound devices. Με 0xFFFF κάθε εντολή γίνεται BROADCAST, που στο
  // Zigbee είναι πολύ αργό (όριο λίγων broadcast το δευτερόλεπτο και
  // επανάληψη από όλους). Γι' αυτό, αν η διεύθυνση δεν είναι έγκυρη,
  // την παίρνουμε από τον πίνακα γειτόνων.
  uint16_t a = 0xFFFF;
  auto list = zbSwitch.getBoundDevices();
  if (!list.empty()) a = list.front()->short_addr;
  if (!validAddr(a)) {
    static uint32_t lastScan = 0;           // ψάχνουμε το πολύ 1 φορά/δευτ.
    if (millis() - lastScan < 1000) return false;
    lastScan = millis();
    a = findChildAddr();
    if (!validAddr(a)) return false;
  }

  nodeB_addr = a;
  Serial.printf("[ZB] Node B συνδέθηκε, διεύθυνση 0x%04X (unicast)\n", nodeB_addr);

  // Ανάβουμε το RGB endpoint ώστε οι αλλαγές χρώματος να φαίνονται.
  zbSwitch.lightOn(EP_B_RGB, nodeB_addr);
  return true;
}

// ---------------------------------------------------------------------
//  Διάβασμα αναλογικού flame sensor με υστέρηση
// ---------------------------------------------------------------------
//  Υστέρηση: για να ΑΝΑΨΕΙ ο συναγερμός θέλει τιμή > όριο + 150,
//  για να ΣΒΗΣΕΙ θέλει τιμή < όριο - 150. Έτσι δεν αναβοσβήνει
//  όταν η τιμή είναι ακριβώς γύρω από το όριο.
int readFlame(bool wasFire) {
  int raw = analogRead(FLAME_PIN);
  int v   = FLAME_HIGH_IS_FIRE ? raw : 4095 - raw;              // "μεγάλο = φωτιά"
  int th  = FLAME_HIGH_IS_FIRE ? FLAME_THRESHOLD : 4095 - FLAME_THRESHOLD;
  if (wasFire) return (v > th - FLAME_HYSTERESIS) ? 1 : 0;
  return (v > th + FLAME_HYSTERESIS) ? 1 : 0;
}

// =====================================================================
//  SETUP — τρέχει μία φορά στην εκκίνηση
// =====================================================================
void setup() {
  Serial.begin(115200);
  delay(500);

  // ---- Είσοδοι ----
  // Τα Gravity κουμπιά έχουν δική τους αντίσταση -> απλό INPUT.
  // Οι αναλογικοί αισθητήρες (νερό, pot, φλόγα) δεν θέλουν pinMode.
  pinMode(BTN_LORA, BTN_MODE);
  pinMode(BTN_ZB,   BTN_MODE);
  analogReadResolution(12);          // ADC 12-bit: τιμές 0 - 4095

  // ---- LoRa ----
  // Λέμε στη βιβλιοθήκη ποια pins χρησιμοποιούμε (δεν είναι τα default).
  SPI.begin(LORA_SCK, LORA_MISO, LORA_MOSI, LORA_NSS);
  LoRa.setPins(LORA_NSS, LORA_RST, LORA_DIO0);

  if (!LoRa.begin(LORA_FREQ)) {
    // Αν φτάσεις εδώ: λάθος καλωδίωση, λάθος τροφοδοσία ή χαλασμένο module.
    Serial.println("LoRa init FAILED - έλεγξε την καλωδίωση");
    while (true) delay(1000);
  }

  // Οι παρακάτω ρυθμίσεις ΠΡΕΠΕΙ να είναι ίδιες και στο Node B,
  // αλλιώς ο ένας δεν "ακούει" τον άλλον.
  LoRa.setSyncWord(0x34);          // "Κωδικός δικτύου": αγνοεί ξένα πακέτα LoRa
  LoRa.setSpreadingFactor(9);      // SF7-12: μεγαλύτερο = πιο μακριά, πιο αργά
  LoRa.setSignalBandwidth(125E3);  // 125 kHz: τυπική τιμή
  LoRa.enableCrc();                // Έλεγχος λαθών: χαλασμένα πακέτα πετιούνται
  Serial.println("LoRa OK");

  // ---- Zigbee (Coordinator) ----
  zbSwitch.setManufacturerAndModel("Thesis", "NodeA-Controller");
  Zigbee.addEndpoint(&zbSwitch);

  // Μετά από κάθε εκκίνηση, το δίκτυο μένει ανοιχτό 180 s ώστε
  // να μπορεί να μπει το Node B. Άναψε το Node B μέσα σε 3 λεπτά!
  Zigbee.setRebootOpenNetwork(180);

  if (!Zigbee.begin(ZIGBEE_COORDINATOR)) {
    Serial.println("Zigbee failed to start, rebooting...");
    ESP.restart();
  }
  Serial.println("Zigbee coordinator OK - περιμένω το Node B...");

  // ---- "Ξέχνα τα πάντα" (factory reset του Zigbee) ----
  // Ο Coordinator θυμάται στη flash όσες συσκευές έχουν μπει ποτέ στο
  // δίκτυο. Αν ΑΛΛΑΞΕΙΣ ΠΛΑΚΕΤΑ στο Node B, ο Node A θα συνεχίσει να
  // στέλνει στην παλιά! Λύση: κράτα πατημένο το κουμπί Zigbee ενώ
  // δίνεις ρεύμα στο Node A (3 s). Σβήνει δίκτυο + συσκευές και
  // ξεκινάει καινούριο. Μετά ανέβασε και το Node B με "Erase All Flash
  // Before Sketch Upload: Enabled" για να ξεχάσει κι αυτό το παλιό δίκτυο.
  if (digitalRead(BTN_ZB) == BTN_PRESSED) {
    Serial.print("Κουμπί Zigbee πατημένο - κράτα το 3 s για reset δικτύου");
    uint32_t t = millis();
    while (digitalRead(BTN_ZB) == BTN_PRESSED && millis() - t < 3000) {
      delay(250);
      Serial.print(".");
    }
    if (millis() - t >= 3000) {
      Serial.println(" RESET δικτύου Zigbee!");
      Zigbee.factoryReset();        // σβήνει τα πάντα και κάνει restart
    }
    Serial.println(" ακυρώθηκε");
  }
}

// =====================================================================
//  LOOP — τρέχει συνέχεια
// =====================================================================
//  Δεν χρησιμοποιούμε delay(): μετράμε χρόνο με millis() ώστε ο κόμβος
//  να ελέγχει συνέχεια κουμπιά και αισθητήρες χωρίς να "κολλάει".
void loop() {
  uint32_t now = millis();

  // ---- Βοήθεια βαθμονόμησης: τιμή flame sensor κάθε 2 s ----
  static uint32_t lastFlameDbg = 0;
  if (now - lastFlameDbg > 2000) {
    lastFlameDbg = now;
    Serial.printf("[FLAME] raw=%d (όριο %d)\n", analogRead(FLAME_PIN), FLAME_THRESHOLD);
    Serial.printf("[POT] raw=%d (hue %d)\n", analogRead(POT_PIN), analogRead(POT_PIN) >> 4);
  }

  // ================================================================
  //  ΜΕΡΟΣ 1: LoRa
  // ================================================================

  // ---- Αισθητήρας νερού: αποστολή κάθε 5 δευτερόλεπτα ----
  static uint32_t lastWater = 0;
  if (now - lastWater > 5000) {
    lastWater = now;

    int raw = analogRead(WATER_PIN);        // 0 (στεγνό) ... 4095 (πολύ νερό)
    int pct = map(raw, 0, 4095, 0, 100);    // σε ποσοστό για ευκολία

    // Μήνυμα σε μορφή JSON. Το "type" λέει στο Node B τι είδους είναι.
    char msg[64];
    snprintf(msg, sizeof(msg), "{\"type\":\"water\",\"raw\":%d,\"pct\":%d}", raw, pct);
    sendLoRa(msg);
  }

  // ---- Κουμπί LoRa: στέλνει εντολή για toggle του LED_LORA ----
  if (btnLora.pressed()) {
    sendLoRa("{\"type\":\"btn\"}");
  }

  // ================================================================
  //  ΜΕΡΟΣ 2: Zigbee
  // ================================================================
  //  Αν το Node B δεν έχει συνδεθεί ακόμα, δεν στέλνουμε τίποτα
  //  από Zigbee (το LoRa όμως συνεχίζει να δουλεύει κανονικά).
  if (!zigbeeReady()) {
    static uint32_t lastMsg = 0;
    if (now - lastMsg > 2000) {
      lastMsg = now;
      Serial.println("[ZB] περιμένω να συνδεθεί το Node B...");
    }
    return;
  }

  // ---- Κουμπί Zigbee: toggle του LED_ZB στο Node B (endpoint 11) ----
  if (btnZb.pressed()) {
    Serial.println("[ZB TX] toggle LED_ZB");
    zbSwitch.lightToggle(EP_B_LED_ZB, nodeB_addr);
  }

  // ---- Flame sensor -> alarm στο Node B (endpoint 12) ----
  //  Στέλνουμε μόνο όταν αλλάζει η κατάσταση (για να μη γεμίζει το
  //  δίκτυο), και επιπλέον κάθε 30 s για σιγουριά (αν χάθηκε κάποιο
  //  μήνυμα ή αν το Node B έκανε restart).
  static int      lastFlame   = -1;
  static uint32_t lastFlameTx = 0;
  int flame = readFlame(lastFlame == 1);   // αναλογική ανάγνωση με υστέρηση

  // Η φλόγα ΤΡΕΜΟΠΑΙΖΕΙ: η μέτρηση πέφτει στιγμιαία κάτω από το όριο
  // πολλές φορές το δευτερόλεπτο. Χωρίς προστασία, το alarm θα αναβόσβηνε
  // και θα γέμιζε το Zigbee με εντολές (στη δοκιμή: 19 αλλαγές σε 30 s).
  // Κανόνας: "ΦΩΤΙΑ" αμέσως, αλλά "OK" μόνο αν δεν έχει φανεί φλόγα
  // για 1.5 s συνεχόμενα.
  static uint32_t lastFireSeen = 0;
  if (flame) lastFireSeen = now;
  else if (lastFlame == 1 && now - lastFireSeen < 1500) flame = 1;

  if (flame != lastFlame || now - lastFlameTx > 30000) {
    lastFlame   = flame;
    lastFlameTx = now;
    Serial.printf("[ZB TX] flame = %s\n", flame ? "ΦΩΤΙΑ" : "OK");
    if (flame) zbSwitch.lightOn(EP_B_FLAME, nodeB_addr);
    else       zbSwitch.lightOff(EP_B_FLAME, nodeB_addr);

    // Μαζί, ξανα-ανάβουμε το RGB endpoint του Node B. Μια ΣΒΗΣΤΗ λάμπα
    // Zigbee αγνοεί τις εντολές χρώματος, και το Node B ξεκινάει με το
    // RGB σβηστό μετά από κάθε restart. Έτσι διορθώνεται μόνο του το
    // πολύ σε 30 s.
    zbSwitch.lightOn(EP_B_RGB, nodeB_addr);
  }

  // ---- Ποτενσιόμετρο -> χρώμα RGB στο Node B (endpoint 10) ----
  //  Το ADC "πηδάει" λίγο (θόρυβος, πτώση τάσης όταν εκπέμπει το LoRa).
  //  Για να μη στέλνουμε εντολές όταν κανείς δεν αγγίζει το κουμπί:
  //   1. μέσος όρος 16 μετρήσεων, κάθε 50 ms
  //   2. η τιμή πρέπει να μείνει σταθερή (±4) σε 3 συνεχόμενες μετρήσεις
  //   3. και να διαφέρει αισθητά (>6) από αυτή που στείλαμε τελευταία
  //   4. το πολύ 5 αποστολές το δευτερόλεπτο (κάθε 200 ms)
  //   5. καμία μέτρηση για 700 ms μετά από κάθε εκπομπή LoRa
  static int      lastHue    = -100;   // τελευταία τιμή που ΣΤΑΛΘΗΚΕ
  static int      prevSample = -100;   // προηγούμενη μέτρηση
  static uint8_t  stableCnt  = 0;      // πόσες συνεχόμενες ίδιες μετρήσεις
  static uint32_t lastSample = 0;
  static uint32_t lastPotTx  = 0;
  if (now - lastSample >= 50) {
    lastSample = now;

    // Όσο εκπέμπει το LoRa (και λίγο μετά) αγνοούμε τις μετρήσεις.
    if (now - loraTxAt < 700) { stableCnt = 0; return; }

    uint32_t sum = 0;
    for (int i = 0; i < 16; i++) sum += analogRead(POT_PIN);
    int hue = (sum / 16) >> 4;            // 0-4095 / 16 = 0-255

    if (abs(hue - prevSample) <= 4) { if (stableCnt < 255) stableCnt++; }
    else                            stableCnt = 0;
    prevSample = hue;

    if (stableCnt >= 2 && abs(hue - lastHue) > 6 && now - lastPotTx >= 200) {
      lastHue   = hue;
      lastPotTx = now;

      uint8_t r, g, b;
      hueToRgb(hue, r, g, b);
      Serial.printf("[ZB TX] RGB %u,%u,%u (hue %d)\n", r, g, b, hue);
      zbSwitch.setLightColor(r, g, b, EP_B_RGB, nodeB_addr);
    }
  }
}