# MQTT Scanner

Σκανάρει τα μηνύματα MQTT, δείχνει από πού ήρθε το καθένα (LoRa ή Zigbee) και φτιάχνει αυτόματα οντότητες στο Home Assistant.

## Ρυθμίσεις

| Ρύθμιση | Τι κάνει | Default |
|---|---|---|
| `topic` | Ποια topics να ακούει (`#` = όλα από κάτω). Πολλά χωρισμένα με κόμμα: `home/lora/#,home/zigbee/#` | `home/#` |
| `auto_discovery` | Να φτιάχνει μόνο του οντότητες μέσω MQTT Discovery | `true` |
| `discovery_prefix` | Το prefix που ακούει το Home Assistant | `homeassistant` |

## Χρήση

1. Start.
2. **Open Web UI**: live πίνακας με όλα τα topics, χωρισμένα σε LoRa και Zigbee.
3. Settings → Devices & services → MQTT: εμφανίζονται οι συσκευές **MQTT Scanner · LoRa** και **MQTT Scanner · Zigbee**.

Το **Log** δείχνει κάθε μήνυμα και κάθε νέα οντότητα που δημιουργείται.
