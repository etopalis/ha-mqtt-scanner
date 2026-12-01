# LoRa + Zigbee + MQTT + Home Assistant

Δύο ESP32-C6 μιλάνε μεταξύ τους με **LoRa** και με **Zigbee**. Ο ένας έχει τους αισθητήρες, ο άλλος στέλνει ό,τι λαμβάνει στο **MQTT** μέσω WiFi, και μια εφαρμογή του **Home Assistant** (το «MQTT Scanner») δείχνει τι ήρθε από ποιον δρόμο και φτιάχνει μόνη της τις οντότητες.

```
Node A (αισθητήρες, κουμπιά) ──LoRa 433 MHz──►  Node B (gateway) ──WiFi/MQTT──► Mosquitto ──► MQTT Scanner ──► Home Assistant
                             ──Zigbee 2.4 GHz─►
```

> Από το 2026 το Home Assistant ονομάζει τα «add-ons» **«apps»**. Είναι το ίδιο πράγμα.

![Node A σε breadboard](hardware/breadboard/breadboard_node_a.png)

## Οδηγοί

| Οδηγός | Τι καλύπτει |
|---|---|
| [docs/odigos_github_windows.pdf](docs/odigos_github_windows.pdf) | **Από Windows στο GitHub**, βήμα-βήμα: εγκατάσταση git, σύνδεση, ανέβασμα, αλλαγές |
| [docs/odigos_addon_mac_windows.pdf](docs/odigos_addon_mac_windows.pdf) | Η εφαρμογή MQTT Scanner: αρχιτεκτονική, αρχεία, εγκατάσταση στο Home Assistant (Mac και Windows) |
| [docs/odigos_lora_zigbee_ha.pdf](docs/odigos_lora_zigbee_ha.pdf) | Το hardware: συνδεσμολογία, κώδικας των δύο κόμβων, ευρήματα από τις δοκιμές |
| [hardware/pcb/schimatiko_carrier.pdf](hardware/pcb/schimatiko_carrier.pdf) | Σχηματικό της πλακέτας, λίστα συνδέσεων, υλικά |

Οι τρεις οδηγοί του `docs/` υπάρχουν και σε Word (`.docx`, ίδιο όνομα αρχείου) για όποιον θέλει να αλλάξει το κείμενο. Τα `.docx` βγαίνουν από τα `docs/src/html2docx.py` και `docs/src/pdf2docx_guide.py`.

## Τι υπάρχει στο repo

```
├── repository.yaml        ← κάνει το repo «αποθετήριο εφαρμογών» για το Home Assistant
├── mqtt_scanner/          ← Η ΕΦΑΡΜΟΓΗ (μόνο αυτόν τον φάκελο διαβάζει το Home Assistant)
│   ├── config.yaml        ← ταυτότητα, δικαιώματα, ρυθμίσεις
│   ├── Dockerfile         ← πώς χτίζεται το container
│   ├── run.sh             ← παίρνει τα στοιχεία MQTT και ξεκινάει το πρόγραμμα
│   └── app/scanner.py     ← το πρόγραμμα: MQTT, discovery, web UI
├── firmware/              ← κώδικας Arduino των δύο ESP32-C6 (δες firmware/README.md)
├── hardware/
│   ├── breadboard/        ← εικόνες σύνδεσης σε breadboard
│   └── pcb/               ← πλακέτα-βάση: .brd, βιβλιοθήκη Fusion, σχηματικό, εικόνες
├── home_assistant/        ← εναλλακτικοί τρόποι χωρίς την εφαρμογή
└── docs/                  ← οι οδηγοί σε PDF
```

## Γρήγορη εγκατάσταση της εφαρμογής

1. Home Assistant: **Settings → Apps → Install app → ⋮ → Repositories**.
2. Πρόσθεσε το URL αυτού του repo και πάτα **Add**.
3. Στο κατάστημα, στην ενότητα **Thesis apps**: **MQTT Scanner → Install → Start**.
4. **Open Web UI** για τον ζωντανό πίνακα των topics.

Χρειάζεται Home Assistant OS (ή Supervised), την εφαρμογή **Mosquitto broker** και την ενσωμάτωση **MQTT**.

## Η πλακέτα

![Η πλακέτα-βάση με τα εξαρτήματα](hardware/pcb/pcb_carrier_me_exartimata.png)

Ίδιο PCB για Node A και Node B. Λεπτομέρειες στο [hardware/README.md](hardware/README.md).

## Κωδικοί

Στο `firmware/node_b_gateway/node_b_gateway.ino` υπάρχουν μόνο τα `YOUR_WIFI`, `YOUR_PASS`, `YOUR_MQTT_PASSWORD`. Τους αληθινούς κωδικούς τους βάζεις σε δικό σου αντίγραφο και **δεν τους ανεβάζεις** εδώ.
