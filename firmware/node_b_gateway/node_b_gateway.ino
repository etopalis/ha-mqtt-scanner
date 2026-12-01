// =====================================================================
//  NODE B  (ESP32-C6 #2) — Κόμβος εκτελεστών + Gateway προς MQTT
// =====================================================================
//
//  ΤΙ ΚΑΝΕΙ ΑΥΤΟΣ Ο ΚΟΜΒΟΣ
//  -----------------------
//  1. Λαμβάνει δεδομένα από το Node A με ΔΥΟ πρωτόκολλα:
//
//     Από LoRa:
//       • νερό        -> publish στο MQTT
//       • κουμπί      -> toggle LED_LORA + publish στο MQTT
//
//     Από Zigbee:
//       • φλόγα       -> ανάβει LED/buzzer alarm + publish στο MQTT
//       • κουμπί      -> toggle LED_ZB + publish στο MQTT
//       • ποτενσιόμ.  -> αλλάζει χρώμα το RGB + publish στο MQTT
//
//  2. Στέλνει ΟΛΑ στον MQTT broker μέσω WiFi. Κάθε μήνυμα έχει το
//     πεδίο "source" που λέει από πού ήρθε: "LoRa" ή "Zigbee".
//
//  MQTT TOPICS
//  -----------
//   home/lora/water     {"source":"LoRa","sensor":"water","raw":..,"pct":..,"rssi":..,"snr":..}
//   home/lora/led       {"source":"LoRa","sensor":"button","led":"ON"/"OFF","rssi":..}
//   home/zigbee/flame   {"source":"Zigbee","sensor":"flame","state":"FIRE"/"OK"}
//   home/zigbee/led     {"source":"Zigbee","sensor":"button","led":"ON"/"OFF"}
//   home/zigbee/rgb     {"source":"Zigbee","sensor":"potentiometer","r":..,"g":..,"b":..}
//   home/status         όλα μαζί κάθε 30 s, χωρισμένα σε "lora" και "zigbee"
//   home/nodeB/online   "online" / "offline" (το "offline" το στέλνει ο broker
//                       μόνος του αν χαθεί το Node B — Last Will)
//
//  Για να τα δεις όλα:   mosquitto_sub -h <broker> -t "home/#" -v
//
//  ΡΟΛΟΣ ΣΤΟ ZIGBEE: END DEVICE
//  ----------------------------
//  Μπαίνει στο δίκτυο που έφτιαξε ο Node A (Coordinator).
//  Προσοχή: WiFi και Zigbee μοιράζονται το ίδιο ράδιο 2.4 GHz στο C6.
//  Δουλεύουν μαζί με εναλλαγή χρόνου (coexistence), αλλά μπορεί κάποιες
//  φορές να υπάρξει μικρή καθυστέρηση στις εντολές Zigbee.
//
//  ΡΥΘΜΙΣΕΙΣ ARDUINO IDE  (Tools)
//  ------------------------------
//    Board:        ESP32C6 Dev Module
//    Zigbee mode:  Zigbee ED (end device)
//    Partition:    Zigbee 4MB with spiffs
//    Την 1η φορά:  Erase All Flash Before Sketch Upload = Enabled
//
//  ΒΙΒΛΙΟΘΗΚΕΣ
//  -----------
//    LoRa (Sandeep Mistry), PubSubClient (Nick O'Leary)
//    Zigbee, WiFi — έρχονται μαζί με το ESP32 core 3.x
// =====================================================================

// ---------------------------------------------------------------------
//  ΔΙΑΚΟΠΤΗΣ ZIGBEE
//   1 = κανονική λειτουργία (LoRa + Zigbee -> MQTT)
//       Tools: Zigbee mode = Zigbee ED, Partition = Zigbee 4MB with spiffs
//   0 = ΜΟΝΟ LoRa -> MQTT (το ράδιο 2.4 GHz μένει ολόκληρο για το WiFi)
//       Tools: Zigbee mode = Disabled, Partition = Default 4MB
// ---------------------------------------------------------------------
#define USE_ZIGBEE  1

#if USE_ZIGBEE && !defined(ZIGBEE_MODE_ED)
#error "Tools -> Zigbee mode -> Zigbee ED (end device)"
#endif

#include <SPI.h>
#include <LoRa.h>
#include <WiFi.h>
#include <PubSubClient.h>   // MQTT client
#include "esp_sleep.h"      // για το "καθάρισμα" του ράδιου στην εκκίνηση
#if USE_ZIGBEE
#include "Zigbee.h"
#include "esp_coexist.h"   // συνύπαρξη WiFi + Zigbee στο ίδιο ράδιο
#endif

// ---------------------------------------------------------------------
//  WiFi / MQTT — ΑΛΛΑΞΕ ΤΑ ΜΕ ΤΑ ΔΙΚΑ ΣΟΥ
// ---------------------------------------------------------------------
const char* WIFI_SSID = "YOUR_WIFI";
const char* WIFI_PASS = "YOUR_PASS";
const char* MQTT_HOST = "192.168.1.100";   // IP του Home Assistant (εκεί τρέχει το Mosquitto add-on)
const int   MQTT_PORT = 1883;
const char* MQTT_ID   = "esp32c6-nodeB";   // μοναδικό όνομα client στον broker

// Το Mosquitto add-on του Home Assistant ΔΕΝ δέχεται ανώνυμες συνδέσεις.
// Φτιάξε έναν χρήστη στο HA (Settings -> People -> Users, π.χ. "mqtt-nodeb")
// και βάλε εδώ το username / password του.
const char* MQTT_USER = "mqtt-nodeb";
const char* MQTT_PASS = "YOUR_MQTT_PASSWORD";

// ---------------------------------------------------------------------
//  PINS: SX1278 LoRa  (ίδια με Node A)
//  Στα GPIO 18-23 ώστε τα GPIO 0-6 (τα μόνα με ADC στο C6) να μείνουν
//  ελεύθερα για τους αναλογικούς αισθητήρες Gravity.
// ---------------------------------------------------------------------
#define LORA_SCK  21     // SPI clock
#define LORA_MISO 22     // SPI: δεδομένα από SX1278 προς ESP
#define LORA_MOSI 23     // SPI: δεδομένα από ESP προς SX1278
#define LORA_NSS  18     // Chip select (επιλογή του SX1278 στο SPI)
#define LORA_RST  19     // Reset του SX1278
#define LORA_DIO0 20     // Interrupt: "τελείωσε η αποστολή / ήρθε πακέτο"
#define LORA_FREQ  433E6

// ---------------------------------------------------------------------
//  PINS: έξοδοι — DFRobot Gravity modules (καλώδιο 3 ποδιών)
// ---------------------------------------------------------------------
//  Τα Gravity LED / buzzer έχουν ήδη αντίσταση πάνω στο πλακάκι,
//  οπότε συνδέονται ΚΑΤΕΥΘΕΙΑΝ (χωρίς 220Ω). HIGH = αναμμένο.
#define LED_LORA   2    // Gravity Digital LED   -> κουμπί LoRa
#define LED_ZB     3    // Gravity Digital LED   -> κουμπί Zigbee
#define FLAME_OUT  4    // Gravity LED ή Gravity Digital Buzzer -> alarm φλόγας
#define RGB_PIN    5    // RGB LED 4 ποδιών: πόδι R (κόκκινο)

// RGB LED με 4 πόδια: R, G, B + ένα κοινό (το ΜΑΚΡΥΤΕΡΟ πόδι).
// Κάθε χρώμα ελέγχεται με PWM από δικό του pin: R=5, G=6, B=7.
// Αν έχεις το Gravity WS2812 (ένα καλώδιο δεδομένων), βάλε true.
#define RGB_IS_WS2812     false
#define RGB_G_PIN         6       // πόδι G (πράσινο)
#define RGB_B_PIN         7       // πόδι B (μπλε)
// Κοινό πόδι στο GND  = common cathode -> false
// Κοινό πόδι στο 3V3  = common anode   -> true
#define RGB_COMMON_ANODE  false

// ---------------------------------------------------------------------
//  ZIGBEE ENDPOINTS  (ίδιοι αριθμοί με το Node A!)
// ---------------------------------------------------------------------
//  Το Node B εμφανίζεται στο δίκτυο Zigbee σαν 3 ξεχωριστές "λάμπες":
#define EP_RGB     10   // Χρωματιστή λάμπα   -> RGB LED (ποτενσιόμετρο)
#define EP_LED_ZB  11   // Απλή on/off λάμπα  -> LED_ZB  (κουμπί Zigbee)
#define EP_FLAME   12   // Απλή on/off λάμπα  -> alarm   (flame sensor)

#if USE_ZIGBEE
ZigbeeColorDimmableLight zbRgb(EP_RGB);
ZigbeeLight              zbLed(EP_LED_ZB);
ZigbeeLight              zbFlame(EP_FLAME);
#endif

WiFiClient   net;          // TCP σύνδεση
PubSubClient mqtt(net);    // MQTT πάνω από τη TCP σύνδεση

// ---------------------------------------------------------------------
//  ΚΟΙΝΗ ΚΑΤΑΣΤΑΣΗ
// ---------------------------------------------------------------------
//  ΣΗΜΑΝΤΙΚΟ: τα callbacks του Zigbee τρέχουν σε ΑΛΛΟ task (νήμα) από
//  το loop(). Η PubSubClient δεν είναι ασφαλής να καλείται από δύο
//  νήματα ταυτόχρονα. Γι' αυτό: στο callback ανάβουμε το LED και
//  σημειώνουμε "έχει αλλαγή" (dirty = true). Το publish στο MQTT
//  γίνεται μετά, μέσα στο loop().
//  Το "volatile" λέει στον compiler ότι η τιμή αλλάζει από άλλο νήμα.

// -- Από Zigbee --
volatile bool    zbLedState = false, zbLedDirty = false;
volatile bool    flameState = false, flameDirty = false;
volatile uint8_t rgbR = 0, rgbG = 0, rgbB = 0;
volatile bool    rgbDirty = false;
volatile uint32_t rgbChangedAt = 0;  // πότε ήρθε η τελευταία αλλαγή χρώματος

// Ποια κομμάτια ξεκίνησαν σωστά (αν λείπει κάτι, τα υπόλοιπα δουλεύουν)
bool loraOk = false;
bool zbOk   = false;

// -- Από LoRa --
bool  loraLedState = false;
int   waterRaw = -1, waterPct = -1;   // -1 = δεν έχει έρθει ακόμα τιμή
int   lastRssi = 0;                   // ισχύς σήματος LoRa (dBm, πιο κοντά στο 0 = καλύτερο)
float lastSnr  = 0;                   // σήμα / θόρυβος (dB, μεγαλύτερο = καλύτερο)

// =====================================================================
//  ZIGBEE CALLBACKS — καλούνται όταν το Node A στέλνει εντολή
// =====================================================================

// Γράφει χρώμα στο RGB LED (0 = σβηστό, 255 = full).
void writeRgb(uint8_t r, uint8_t g, uint8_t b) {
#if RGB_IS_WS2812
  // Έτοιμη συνάρτηση του ESP32 core για LED τύπου WS2812 (NeoPixel)
  rgbLedWrite(RGB_PIN, r, g, b);
#else
  if (RGB_COMMON_ANODE) {        // στο common anode η λογική είναι ανάποδη
    r = 255 - r; g = 255 - g; b = 255 - b;
  }
  ledcWrite(RGB_PIN,   r);
  ledcWrite(RGB_G_PIN, g);
  ledcWrite(RGB_B_PIN, b);
#endif
}

// Ήρθε νέο χρώμα / φωτεινότητα / on-off για το RGB (endpoint 10).
//   state = αναμμένο ή σβηστό
//   r,g,b = χρώμα (0-255)
//   level = φωτεινότητα (0-255)
void onRgbChange(bool state, uint8_t r, uint8_t g, uint8_t b, uint8_t level) {
  if (!state) {
    r = g = b = 0;
  } else {
    // Εφαρμόζουμε τη φωτεινότητα στο χρώμα
    r = (uint16_t)r * level / 255;
    g = (uint16_t)g * level / 255;
    b = (uint16_t)b * level / 255;
  }
  writeRgb(r, g, b);
  rgbR = r; rgbG = g; rgbB = b;
  rgbChangedAt = millis();
  rgbDirty = true;               // -> το loop() θα κάνει publish
}

// Κουμπί Zigbee πατήθηκε στο Node A (endpoint 11).
void onLedZbChange(bool state) {
  digitalWrite(LED_ZB, state);
  zbLedState = state;
  zbLedDirty = true;
}

// Αλλαγή κατάστασης flame sensor στο Node A (endpoint 12).
void onFlameChange(bool state) {
  digitalWrite(FLAME_OUT, state);
  flameState = state;
  flameDirty = true;
}

// =====================================================================
//  WiFi / MQTT
// =====================================================================

// Σύνδεση στο WiFi με όριο 15 s (για να μην κολλάει για πάντα).
void connectWiFi() {
  // Όταν αποτυγχάνει η σύνδεση, τυπώνουμε τον ΛΟΓΟ (reason code).
  // Συνηθισμένοι: 15/204 = λάθος κωδικός, 201 = δεν βρέθηκε το δίκτυο,
  // 2/202 = πρόβλημα αυθεντικοποίησης/ασφάλειας.
  static bool handlerSet = false;
  if (!handlerSet) {
    handlerSet = true;
    WiFi.onEvent([](WiFiEvent_t e, WiFiEventInfo_t info) {
      Serial.printf("[WiFi] αποσύνδεση, reason=%d\n", info.wifi_sta_disconnected.reason);
    }, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  }
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("WiFi");
  uint32_t t = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t < 15000) {
    delay(500);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print(" OK, IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println(" FAILED (θα ξαναδοκιμάσει)");
  }
}

// Σύνδεση στο MQTT χωρίς να μπλοκάρει: δοκιμάζει το πολύ κάθε 3 s.
// Ορίζουμε και "Last Will": αν το Node B χαθεί ξαφνικά, ο broker
// γράφει μόνος του "offline" στο home/nodeB/online.
void ensureMQTT() {
  static uint32_t lastTry = 0;
  if (mqtt.connected() || WiFi.status() != WL_CONNECTED) return;
  if (millis() - lastTry < 3000) return;
  lastTry = millis();

  //           client id, user, pass, will topic,          qos, retain, will msg
  if (mqtt.connect(MQTT_ID, MQTT_USER, MQTT_PASS, "home/nodeB/online", 0, true, "offline")) {
    Serial.println("MQTT connected");
    mqtt.publish("home/nodeB/online", "online", true);   // retained
  } else {
    Serial.printf("MQTT failed rc=%d\n", mqtt.state());
  }
}

// Βοηθητική: publish στο MQTT + εκτύπωση στο Serial Monitor.
// retain = true: ο broker κρατάει το τελευταίο μήνυμα κάθε topic, ώστε
// όταν κάνεις restart το Home Assistant να δείχνει αμέσως την τελευταία
// τιμή αντί για "Unknown".
void pub(const char* topic, const char* payload) {
  if (mqtt.connected()) mqtt.publish(topic, payload, true);
  Serial.printf("[MQTT] %s  %s\n", topic, payload);
}

// =====================================================================
//  LoRa: επεξεργασία ενός πακέτου που ήρθε από το Node A
// =====================================================================
void handleLoRaPacket(const String& msg) {
  // ---- Πακέτο νερού: {"type":"water","raw":1234,"pct":30} ----
  if (msg.indexOf("\"water\"") >= 0) {
    // Απλό "parse" χωρίς βιβλιοθήκη JSON: βρίσκουμε το κλειδί και
    // διαβάζουμε τον αριθμό που ακολουθεί.
    int i = msg.indexOf("\"raw\":");
    int j = msg.indexOf("\"pct\":");
    if (i >= 0) waterRaw = msg.substring(i + 6).toInt();
    if (j >= 0) waterPct = msg.substring(j + 6).toInt();

    char p[128];
    snprintf(p, sizeof(p),
      "{\"source\":\"LoRa\",\"sensor\":\"water\",\"raw\":%d,\"pct\":%d,\"rssi\":%d,\"snr\":%.1f}",
      waterRaw, waterPct, lastRssi, lastSnr);
    pub("home/lora/water", p);
  }
  // ---- Πακέτο κουμπιού: {"type":"btn"} ----
  else if (msg.indexOf("\"btn\"") >= 0) {
    loraLedState = !loraLedState;            // αλλάζουμε κατάσταση
    digitalWrite(LED_LORA, loraLedState);

    char p[96];
    snprintf(p, sizeof(p),
      "{\"source\":\"LoRa\",\"sensor\":\"button\",\"led\":\"%s\",\"rssi\":%d}",
      loraLedState ? "ON" : "OFF", lastRssi);
    pub("home/lora/led", p);
  }
  // ---- Άγνωστο πακέτο ----
  else {
    Serial.println("[LoRa] άγνωστο μήνυμα, αγνοείται");
  }
}

// =====================================================================
//  SETUP
// =====================================================================
void setup() {
  Serial.begin(115200);

  // ------------------------------------------------------------------
  //  ΚΑΘΑΡΙΣΜΑ ΡΑΔΙΟΥ ΣΤΗΝ ΕΚΚΙΝΗΣΗ  (πολύ σημαντικό!)
  // ------------------------------------------------------------------
  //  Πρόβλημα που βρήκαμε στις δοκιμές: αφού τρέξει το Zigbee, ένα απλό
  //  restart (κουμπί RESET, upload, ESP.restart) ΔΕΝ μηδενίζει το ράδιο
  //  2.4 GHz. Στην επόμενη εκκίνηση το WiFi είναι "κουφό": η σάρωση
  //  βρίσκει 0 δίκτυα (reason 201), ενώ ο router είναι δίπλα. Μόνο το
  //  κόψιμο ρεύματος το διόρθωνε.
  //  Λύση: αν η εκκίνηση ΔΕΝ είναι από ρεύμα (POWERON) ούτε από deep
  //  sleep, κάνουμε ένα στιγμιαίο deep sleep 0.3 s. Το deep sleep σβήνει
  //  εντελώς το ράδιο, όπως το κόψιμο ρεύματος, και ξυπνάμε "καθαροί".
  esp_reset_reason_t why = esp_reset_reason();
  if (why != ESP_RST_POWERON && why != ESP_RST_DEEPSLEEP) {
    esp_sleep_enable_timer_wakeup(300000);   // 0.3 s σε μικροδευτερόλεπτα
    esp_deep_sleep_start();                  // δεν επιστρέφει: ξαναξεκινάει το setup()
  }
  delay(500);

  // ---- Έξοδοι ----
  pinMode(LED_LORA,  OUTPUT);
  pinMode(LED_ZB,    OUTPUT);
  pinMode(FLAME_OUT, OUTPUT);

#if !RGB_IS_WS2812
  // PWM για κλασικό RGB: 5 kHz, 8-bit (0-255)
  ledcAttach(RGB_PIN,   5000, 8);
  ledcAttach(RGB_G_PIN, 5000, 8);
  ledcAttach(RGB_B_PIN, 5000, 8);
#endif
  writeRgb(0, 0, 0);

  // ---- Τεστ λυχνιών στην εκκίνηση ----
  // Ανάβει κάθε έξοδο για 0.6 s με τη σειρά, ώστε να ελέγχεις με το
  // μάτι την καλωδίωση: LED LoRa (GPIO 2) -> LED Zigbee (3) -> alarm (4)
  // -> RGB κόκκινο (5) -> πράσινο (6) -> μπλε (7). Αν κάποιο δεν ανάψει,
  // το καλώδιό του δεν είναι στο σωστό pin (ή είναι ανάποδα + / -).
  Serial.println("Τεστ λυχνιών: LoRa(2) Zigbee(3) alarm(4) R(5) G(6) B(7)");
  digitalWrite(LED_LORA, HIGH);  delay(600); digitalWrite(LED_LORA, LOW);
  digitalWrite(LED_ZB, HIGH);    delay(600); digitalWrite(LED_ZB, LOW);
  digitalWrite(FLAME_OUT, HIGH); delay(600); digitalWrite(FLAME_OUT, LOW);
  writeRgb(255, 0, 0); delay(600);
  writeRgb(0, 255, 0); delay(600);
  writeRgb(0, 0, 255); delay(600);
  writeRgb(0, 0, 0);

  // ---- LoRa (ίδιες ρυθμίσεις με το Node A) ----
  SPI.begin(LORA_SCK, LORA_MISO, LORA_MOSI, LORA_NSS);
  LoRa.setPins(LORA_NSS, LORA_RST, LORA_DIO0);
  // Αν λείπει το SX1278 ΔΕΝ κολλάμε: συνεχίζουμε με WiFi/MQTT/Zigbee.
  loraOk = LoRa.begin(LORA_FREQ);
  if (!loraOk) {
    Serial.println("LoRa init FAILED - έλεγξε την καλωδίωση (συνεχίζουμε χωρίς LoRa)");
  } else {
    LoRa.setSyncWord(0x34);
    LoRa.setSpreadingFactor(9);
    LoRa.setSignalBandwidth(125E3);
    LoRa.enableCrc();
    Serial.println("LoRa OK");
  }

  // ---- WiFi ΠΡΙΝ το Zigbee ----
  // Ξεκινάμε πρώτα WiFi ώστε να έχει "κλειδώσει" κανάλι, και μετά
  // το Zigbee μοιράζεται το ράδιο μαζί του.
  connectWiFi();
  mqtt.setServer(MQTT_HOST, MQTT_PORT);

#if USE_ZIGBEE
  // ---- Zigbee (End Device) ----
  zbRgb.setManufacturerAndModel("Thesis", "NodeB-Actuators");

  // Συνδέουμε κάθε endpoint με τη συνάρτηση που θα καλείται
  zbRgb.onLightChangeRgb(onRgbChange);
  zbLed.onLightChange(onLedZbChange);
  zbFlame.onLightChange(onFlameChange);

  Zigbee.addEndpoint(&zbRgb);
  Zigbee.addEndpoint(&zbLed);
  Zigbee.addEndpoint(&zbFlame);

  // Αν το Node B είχε ήδη μπει σε δίκτυο και ο Node A είναι κλειστός,
  // το begin() αποτυγχάνει. ΔΕΝ κάνουμε restart (θα γινόταν ατέρμονο
  // loop): συνεχίζουμε με WiFi/MQTT/LoRa. Όταν ανάψει ο Node A, πάτα
  // RESET στο Node B για να ξαναμπεί στο Zigbee.
  // ΣΥΝΥΠΑΡΞΗ WiFi + Zigbee: το ESP32-C6 έχει ΕΝΑ ράδιο 2.4 GHz.
  // Με αυτή την κλήση ο "διαιτητής" (coexistence) μοιράζει τον χρόνο
  // του ράδιου ανάμεσα στα δύο. Το WiFi πρέπει να έχει ήδη ξεκινήσει.
  // Η Espressif το υποστηρίζει για WiFi station + Zigbee End Device.
  esp_coex_wifi_i154_enable();

  zbOk = Zigbee.begin();          // χωρίς όρισμα = End Device
  if (!zbOk) {
    Serial.println("Zigbee δεν ξεκίνησε (είναι αναμμένο το Node A;) - συνεχίζουμε χωρίς Zigbee");
    return;
  }

  // Περιμένουμε να μπει στο δίκτυο του Node A.
  // (Ο Node A πρέπει να έχει ανοίξει μέσα στα τελευταία 3 λεπτά.)
  // Περιμένουμε το πολύ 10 s. Αν δεν βρεθεί ο Node A, ΣΥΝΕΧΙΖΟΥΜΕ:
  // το Zigbee συνεχίζει να ψάχνει μόνο του στο παρασκήνιο, ενώ το
  // loop() ήδη ακούει LoRa. Έτσι το LoRa δουλεύει και χωρίς Zigbee.
  Serial.print("Σύνδεση στο Zigbee δίκτυο");
  uint32_t zbStart = millis();
  while (!Zigbee.connected() && millis() - zbStart < 10000) {
    Serial.print(".");
    delay(200);
  }
  if (Zigbee.connected()) Serial.println(" OK");
  else Serial.println(" όχι ακόμα (συνεχίζει στο παρασκήνιο, το LoRa δουλεύει)");
#else
  Serial.println("Zigbee ΑΠΕΝΕΡΓΟΠΟΙΗΜΕΝΟ (USE_ZIGBEE 0): μόνο LoRa -> MQTT");
#endif
}

// =====================================================================
//  LOOP
// =====================================================================
void loop() {
  // Μήνυμα μία φορά όταν το Zigbee συνδεθεί αργότερα (μετά το setup)
#if USE_ZIGBEE
  static bool zbWasConnected = false;
  if (Zigbee.connected() && !zbWasConnected) {
    zbWasConnected = true;
    Serial.println("[Zigbee] συνδέθηκε στο δίκτυο του Node A");
    // Κανόνας του Zigbee: μια ΣΒΗΣΤΗ λάμπα αγνοεί τις εντολές χρώματος.
    // Μετά από κάθε restart το RGB endpoint ξεκινάει σβηστό, οπότε το
    // "ανάβουμε" εμείς (λογικά, με πλήρη φωτεινότητα) για να δέχεται
    // τα χρώματα από το ποτενσιόμετρο του Node A.
    zbRgb.setLightState(true);
    zbRgb.setLightLevel(255);
  }
#endif

  // ----------------------------------------------------------------
  //  1. Συντήρηση WiFi / MQTT (επανασύνδεση αν χαθούν)
  // ----------------------------------------------------------------
  static uint32_t lastWifiTry = 0;
  if (WiFi.status() != WL_CONNECTED && millis() - lastWifiTry > 10000) {
    lastWifiTry = millis();
    WiFi.reconnect();
  }
  ensureMQTT();
  mqtt.loop();   // πρέπει να καλείται συχνά για να μένει ζωντανή η σύνδεση

  // ----------------------------------------------------------------
  //  2. LoRa: ήρθε πακέτο;
  // ----------------------------------------------------------------
  int size = loraOk ? LoRa.parsePacket() : 0;   // 0 = τίποτα, >0 = μέγεθος πακέτου
  if (size > 0) {
    String msg;
    while (LoRa.available()) msg += (char)LoRa.read();
    lastRssi = LoRa.packetRssi();
    lastSnr  = LoRa.packetSnr();
    // Έλεγχος: τα δικά μας μηνύματα είναι JSON ({...}) και το RSSI είναι
    // ΠΑΝΤΑ αρνητικό. Αν όχι, το πακέτο είναι "σκουπίδια": συνήθως χαλαρό
    // καλώδιο SPI (MISO/MOSI/SCK/NSS) ή GND στο SX1278.
    bool valid = msg.length() >= 2 && msg[0] == '{' &&
                 msg[msg.length() - 1] == '}' && lastRssi < 0;
    if (!valid) {
      Serial.printf("[LoRa] ΚΑΤΕΣΤΡΑΜΜΕΝΟ πακέτο (μήκος %d, RSSI %d) - έλεγξε τα καλώδια του SX1278\n",
                    msg.length(), lastRssi);
    } else {
      Serial.printf("[LoRa RX %d dBm, SNR %.1f] %s\n", lastRssi, lastSnr, msg.c_str());
      handleLoRaPacket(msg);
    }
  }

  // ----------------------------------------------------------------
  //  3. Zigbee: έγινε κάποια αλλαγή από τα callbacks; -> MQTT
  // ----------------------------------------------------------------
  if (zbLedDirty) {
    zbLedDirty = false;
    char p[80];
    snprintf(p, sizeof(p),
      "{\"source\":\"Zigbee\",\"sensor\":\"button\",\"led\":\"%s\"}",
      zbLedState ? "ON" : "OFF");
    pub("home/zigbee/led", p);
  }

  if (flameDirty) {
    flameDirty = false;
    char p[80];
    snprintf(p, sizeof(p),
      "{\"source\":\"Zigbee\",\"sensor\":\"flame\",\"state\":\"%s\"}",
      flameState ? "FIRE" : "OK");
    pub("home/zigbee/flame", p);
  }

  // Το Zigbee στέλνει το χρώμα σε ΔΥΟ κομμάτια (συντεταγμένες X και Y),
  // οπότε το callback καλείται 2 φορές: η πρώτη με "μισό" (παλιό) χρώμα.
  // Περιμένουμε 150 ms ησυχίας και κάνουμε ΕΝΑ publish με το τελικό.
  if (rgbDirty && millis() - rgbChangedAt >= 150) {
    rgbDirty = false;
    char p[100];
    snprintf(p, sizeof(p),
      "{\"source\":\"Zigbee\",\"sensor\":\"potentiometer\",\"r\":%u,\"g\":%u,\"b\":%u}",
      rgbR, rgbG, rgbB);
    pub("home/zigbee/rgb", p);
  }

  // ----------------------------------------------------------------
  //  4. Συνολική κατάσταση κάθε 30 s, χωρισμένη ανά πρωτόκολλο
  // ----------------------------------------------------------------
  static uint32_t lastStatus = 0;
  if (millis() - lastStatus > 30000) {
    lastStatus = millis();
    char p[256];
    snprintf(p, sizeof(p),
      "{\"lora\":{\"water_pct\":%d,\"led\":\"%s\",\"rssi\":%d,\"snr\":%.1f},"
      "\"zigbee\":{\"flame\":\"%s\",\"led\":\"%s\",\"rgb\":[%u,%u,%u]}}",
      waterPct, loraLedState ? "ON" : "OFF", lastRssi, lastSnr,
      flameState ? "FIRE" : "OK", zbLedState ? "ON" : "OFF", rgbR, rgbG, rgbB);
    pub("home/status", p);
  }
}
