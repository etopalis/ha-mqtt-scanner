#!/command/with-contenv bashio
# =====================================================================
#  run.sh — Το πρώτο πράγμα που τρέχει μέσα στο container
# =====================================================================
#  Δουλειά του: να μαζέψει ρυθμίσεις από το Home Assistant και να τις
#  δώσει στο Python πρόγραμμα ως μεταβλητές περιβάλλοντος (env vars).
#
#  "bashio" = βιβλιοθήκη της HA για bash:
#    bashio::services mqtt "host"   -> στοιχεία του Mosquitto add-on
#    bashio::config 'topic'         -> ρύθμιση από την καρτέλα Configuration
#    bashio::log.info "..."         -> γράφει στην καρτέλα "Log"

bashio::log.info "Ξεκινάει το MQTT Scanner..."

# ---- Στοιχεία σύνδεσης MQTT (τα δίνει αυτόματα το Supervisor) ----
if ! bashio::services.available "mqtt"; then
    bashio::exit.nok "Δεν βρέθηκε MQTT broker. Εγκατέστησε την εφαρμογή Mosquitto broker."
fi
export MQTT_HOST="$(bashio::services mqtt 'host')"
export MQTT_PORT="$(bashio::services mqtt 'port')"
export MQTT_USER="$(bashio::services mqtt 'username')"
export MQTT_PASS="$(bashio::services mqtt 'password')"

# ---- Ρυθμίσεις του χρήστη ----
export SCAN_TOPIC="$(bashio::config 'topic')"
export AUTO_DISCOVERY="$(bashio::config 'auto_discovery')"
export DISCOVERY_PREFIX="$(bashio::config 'discovery_prefix')"

bashio::log.info "Broker: ${MQTT_HOST}:${MQTT_PORT}  |  Topic: ${SCAN_TOPIC}  |  Discovery: ${AUTO_DISCOVERY}"

# exec = το Python παίρνει τη θέση του script (σωστό σταμάτημα με Stop)
# -u   = χωρίς buffer, ώστε τα print να φαίνονται αμέσως στο Log
exec python3 -u /app/scanner.py
