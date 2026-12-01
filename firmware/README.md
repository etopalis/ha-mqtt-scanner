# Κώδικας των δύο κόμβων (Arduino, ESP32-C6)

| | Node A: `node_a_sensors` | Node B: `node_b_gateway` |
|---|---|---|
| Ρόλος | Αισθητήρες και κουμπιά. Στέλνει με LoRa και Zigbee. Δεν έχει WiFi | Λαμβάνει LoRa και Zigbee, στέλνει στο MQTT με WiFi |
| Zigbee | Coordinator | End Device |

## Τι χρειάζεται

- Arduino IDE (ή VS Code με arduino-cli) και **esp32 by Espressif Systems 3.x** (δοκιμάστηκε με 3.3.10).
- Βιβλιοθήκες: **LoRa** (Sandeep Mistry) και **PubSubClient** (Nick O'Leary).

## Ρυθμίσεις πλακέτας (Tools)

| | Node A | Node B |
|---|---|---|
| Board | ESP32C6 Dev Module | ESP32C6 Dev Module |
| USB CDC On Boot | Enabled | Enabled |
| Zigbee mode | Zigbee ZCZR (coordinator/router) | Zigbee ED (end device) |
| Partition Scheme | Zigbee ZCZR 4MB with spiffs | **Custom** (χρησιμοποιεί το `partitions.csv` δίπλα στο `.ino`) |
| Erase All Flash | Μόνο όταν θες νέο δίκτυο Zigbee | Μόνο όταν θες νέο δίκτυο Zigbee |

## Πριν ανεβάσεις το Node B

Σε **δικό σου αντίγραφο** του `node_b_gateway.ino` (όχι σε αυτό του repo) βάλε τα στοιχεία σου:

```cpp
const char* WIFI_SSID = "YOUR_WIFI";
const char* WIFI_PASS = "YOUR_PASS";
const char* MQTT_HOST = "192.168.1.100";        // IP του Home Assistant
const char* MQTT_USER = "mqtt-nodeb";
const char* MQTT_PASS = "YOUR_MQTT_PASSWORD";
```

## Διακόπτες μέσα στον κώδικα

| Διακόπτης | Αρχείο | Τιμές |
|---|---|---|
| `USE_ZIGBEE` | Node B | `1` = LoRa + Zigbee (κανονικά). `0` = μόνο LoRa (τότε Zigbee mode = Disabled) |
| `BTN_TO_GND` | Node A | `0` = κουμπιά Gravity (breadboard). `1` = κουμπιά προς GND, όπως στο PCB |
| `RGB_COMMON_ANODE` | Node B | `false` = RGB κοινής καθόδου. `true` = κοινής ανόδου |
| `LORA_NSS`, `LORA_RST` | και τα δύο | GPIO 18 και 19. Αν στο breadboard τα έχεις ανάποδα, άλλαξέ τα εδώ |

## Σειρά εκκίνησης

1. Ανέβασε και άναψε το **Node A**. Ανοίγει το δίκτυο Zigbee για 3 λεπτά.
2. Μέσα σε αυτά τα 3 λεπτά άναψε το **Node B**.
3. Στο Serial Monitor του Node B (115200) πρέπει να δεις: `LoRa OK`, `WiFi.... OK`, `MQTT connected`, `[Zigbee] συνδέθηκε στο δίκτυο του Node A`.

Αν αλλάξεις πλακέτα στο Node B: κράτα πατημένο το κουμπί Zigbee 3 s ενώ δίνεις ρεύμα στο Node A (reset δικτύου), και ανέβασε το Node B μία φορά με Erase All Flash.

Τα ευρήματα από τις δοκιμές (π.χ. γιατί το Node B κάνει ένα στιγμιαίο deep sleep στην εκκίνηση) είναι στο `docs/odigos_lora_zigbee_ha.pdf`, σελίδες 2–4.
