"""
=====================================================================
 scanner.py — Η "καρδιά" του add-on
=====================================================================
 Τι κάνει:
   1. Συνδέεται στον MQTT broker (Mosquitto add-on).
   2. Κάνει subscribe στο topic της ρύθμισης (π.χ. "home/#") και
      "σκανάρει" ό,τι μήνυμα περνάει.
   3. Για κάθε μήνυμα βρίσκει την ΠΗΓΗ: LoRa ή Zigbee
      (από το πεδίο "source" του JSON ή από το όνομα του topic).
   4. Αν είναι ενεργό το auto_discovery, στέλνει στο Home Assistant
      μηνύματα "MQTT Discovery" ώστε να φτιαχτούν ΜΟΝΑ ΤΟΥΣ οι
      οντότητες (sensors), χωρίς να γράψεις YAML.
   5. Τρέχει έναν μικρό web server (θύρα 8099) που δείχνει live όλα
      τα topics σε πίνακα — αυτό ανοίγει με το "Open Web UI".

 Χρησιμοποιεί μόνο: Python standard library + paho-mqtt.
=====================================================================
"""

import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import paho.mqtt.client as mqtt

# ---------------------------------------------------------------------
#  1. Ρυθμίσεις — έρχονται από το run.sh ως μεταβλητές περιβάλλοντος
# ---------------------------------------------------------------------
MQTT_HOST = os.environ.get("MQTT_HOST", "core-mosquitto")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_USER = os.environ.get("MQTT_USER", "")
MQTT_PASS = os.environ.get("MQTT_PASS", "")
SCAN_TOPIC = os.environ.get("SCAN_TOPIC", "home/#")
AUTO_DISCOVERY = os.environ.get("AUTO_DISCOVERY", "true").lower() == "true"
DISCOVERY_PREFIX = os.environ.get("DISCOVERY_PREFIX", "homeassistant")
WEB_PORT = int(os.environ.get("WEB_PORT", "8099"))

# Πεδία του JSON που είναι "μεταδεδομένα" και όχι μετρήσεις,
# άρα δεν φτιάχνουμε οντότητα γι' αυτά.
META_KEYS = {"source", "sensor", "type"}

# ---------------------------------------------------------------------
#  2. Μνήμη του scanner
# ---------------------------------------------------------------------
#  topics[topic] = { payload, source, count, last_seen }
#  Το "lock" χρειάζεται γιατί το MQTT και ο web server τρέχουν σε
#  διαφορετικά νήματα (threads) και διαβάζουν/γράφουν το ίδιο dict.
topics = {}
lock = threading.Lock()

# Ποιες οντότητες έχουμε ήδη "ανακοινώσει" στο HA (για να μην
# στέλνουμε discovery σε κάθε μήνυμα).
announced = set()


def log(msg):
    """Ό,τι τυπώνουμε εμφανίζεται στην καρτέλα Log του add-on."""
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def slugify(text):
    """'home/lora/water' -> 'home_lora_water' (ασφαλές για ids)."""
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


# ---------------------------------------------------------------------
#  3. Αναγνώριση πηγής: LoRa ή Zigbee;
# ---------------------------------------------------------------------
def detect_source(topic, data):
    # α) Αν το μήνυμα είναι JSON με πεδίο "source" (όπως στέλνει το Node B)
    if isinstance(data, dict) and "source" in data:
        return str(data["source"])
    # β) Αλλιώς κοιτάμε το όνομα του topic
    t = topic.lower()
    if "lora" in t:
        return "LoRa"
    if "zigbee" in t:
        return "Zigbee"
    return "Άλλο"


# ---------------------------------------------------------------------
#  4. MQTT Discovery — αυτόματη δημιουργία οντοτήτων στο HA
# ---------------------------------------------------------------------
#  Το Home Assistant "ακούει" στο topic:
#      homeassistant/<τύπος>/<id>/config
#  Αν εκεί στείλουμε ένα JSON που περιγράφει έναν sensor, το HA
#  φτιάχνει μόνο του την οντότητα. Με retain=True ο broker το
#  θυμάται, οπότε η οντότητα μένει και μετά από restart.
def announce(client, topic, key, value, source):
    uid = slugify(f"mqtt_scanner_{topic}_{key or 'value'}")
    if uid in announced:
        return
    announced.add(uid)

    last_part = topic.split("/")[-1]
    name = f"{last_part} {key}" if key else last_part

    config = {
        "name": name,
        "unique_id": uid,
        "state_topic": topic,
        # Μία "συσκευή" ανά πηγή: "MQTT Scanner · LoRa", "MQTT Scanner · Zigbee"
        "device": {
            # (το "or 'other'" γιατί ελληνικά γράμματα όπως "Άλλο" δίνουν κενό slug)
            "identifiers": [f"mqtt_scanner_{slugify(source) or 'other'}"],
            "name": f"MQTT Scanner · {source}",
            "manufacturer": "MQTT Scanner add-on",
            "model": source,
        },
    }
    if key:
        # Το HA παίρνει την τιμή από το συγκεκριμένο πεδίο του JSON
        config["value_template"] = "{{ value_json['%s'] }}" % key
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        # Αριθμός -> το HA κρατάει ιστορικό και φτιάχνει γράφημα
        config["state_class"] = "measurement"

    disc_topic = f"{DISCOVERY_PREFIX}/sensor/{uid}/config"
    client.publish(disc_topic, json.dumps(config), retain=True)
    log(f"[discovery] νέα οντότητα: '{config['device']['name']}' -> {name}")


# ---------------------------------------------------------------------
#  5. MQTT callbacks
# ---------------------------------------------------------------------
def on_connect(client, userdata, flags, reason_code, properties):
    """Καλείται όταν συνδεθούμε (και σε κάθε επανασύνδεση)."""
    if reason_code.is_failure:
        log(f"[mqtt] αποτυχία σύνδεσης: {reason_code}")
        return
    log(f"[mqtt] συνδέθηκα στο {MQTT_HOST}:{MQTT_PORT}, subscribe σε '{SCAN_TOPIC}'")
    # Η ρύθμιση "topic" μπορεί να έχει πολλά topics χωρισμένα με κόμμα,
    # π.χ. "home/lora/#,home/zigbee/#" (χρήσιμο όταν ο broker έχει και
    # μηνύματα από άλλα project που δεν θέλουμε να σκανάρουμε).
    for t in SCAN_TOPIC.split(","):
        if t.strip():
            client.subscribe(t.strip())


def on_disconnect(client, userdata, flags, reason_code, properties):
    log(f"[mqtt] αποσύνδεση ({reason_code}) — θα ξαναδοκιμάσει μόνο του")


def on_message(client, userdata, msg):
    """Καλείται για ΚΑΘΕ μήνυμα που περνάει από το topic που ακούμε."""
    payload = msg.payload.decode("utf-8", errors="replace")

    # Είναι JSON; Αν όχι, το κρατάμε ως απλό κείμενο.
    try:
        data = json.loads(payload)
    except ValueError:
        data = None

    source = detect_source(msg.topic, data)

    # Ενημέρωση της μνήμης (για το web UI)
    with lock:
        entry = topics.setdefault(msg.topic, {"count": 0})
        entry["payload"] = payload
        entry["source"] = source
        entry["count"] += 1
        entry["last_seen"] = time.time()

    log(f"[{source:>6}] {msg.topic}  {payload}")

    # Αυτόματη δημιουργία οντοτήτων
    if not AUTO_DISCOVERY:
        return
    if isinstance(data, dict):
        # Μία οντότητα για κάθε απλό πεδίο του JSON (αριθμός / κείμενο)
        for key, value in data.items():
            if key in META_KEYS or isinstance(value, (dict, list)):
                continue
            announce(client, msg.topic, key, value, source)
    elif data is None or not isinstance(data, list):
        # Απλό κείμενο ή σκέτος αριθμός (π.χ. "online")
        announce(client, msg.topic, None, data, source)


# ---------------------------------------------------------------------
#  6. Web UI (Ingress)
# ---------------------------------------------------------------------
#  Μια σελίδα HTML που κάθε 2 δευτερόλεπτα ζητάει το "api/topics"
#  και ξαναζωγραφίζει τον πίνακα. Τα URL είναι ΣΧΕΤΙΚΑ (χωρίς "/"
#  μπροστά) γιατί το HA τα σερβίρει κάτω από ένα δικό του path.
PAGE = """<!doctype html>
<html lang="el"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MQTT Scanner</title>
<style>
 body{font-family:system-ui,sans-serif;margin:16px;background:#fafafa;color:#222}
 h1{font-size:20px;font-weight:500}
 table{border-collapse:collapse;width:100%;background:#fff}
 th,td{padding:6px 8px;border-bottom:1px solid #e5e5e5;text-align:left;font-size:14px;vertical-align:top}
 th{background:#f0f0f0;font-weight:500}
 td.p{font-family:ui-monospace,monospace;word-break:break-all}
 .b{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px}
 .LoRa{background:#e1f5ee;color:#085041}.Zigbee{background:#eeedfe;color:#3c3489}
 .other{background:#eee;color:#444}
 @media (prefers-color-scheme:dark){body{background:#1c1c1c;color:#ddd}
  table{background:#262626}th{background:#333}th,td{border-color:#3a3a3a}}
</style></head><body>
<h1>MQTT Scanner</h1>
<p id="info">Φόρτωση...</p>
<table><thead><tr><th>Πηγή</th><th>Topic</th><th>Τελευταίο μήνυμα</th><th>#</th><th>Πριν</th></tr></thead>
<tbody id="rows"></tbody></table>
<script>
function td(text, cls){const c=document.createElement('td');c.textContent=text;if(cls)c.className=cls;return c;}
async function refresh(){
  try{
    const r = await fetch('api/topics'); const d = await r.json();
    const body = document.getElementById('rows'); body.innerHTML='';
    const now = Date.now()/1000;
    d.topics.forEach(t=>{
      const tr=document.createElement('tr');
      const s=document.createElement('td'); const b=document.createElement('span');
      b.textContent=t.source; b.className='b '+(t.source==='LoRa'||t.source==='Zigbee'?t.source:'other');
      s.appendChild(b); tr.appendChild(s);
      tr.appendChild(td(t.topic)); tr.appendChild(td(t.payload,'p'));
      tr.appendChild(td(t.count)); tr.appendChild(td(Math.round(now-t.last_seen)+' s'));
      body.appendChild(tr);
    });
    document.getElementById('info').textContent =
      'Ακούω: '+d.scan_topic+'  |  topics: '+d.topics.length+'  |  οντότητες που φτιάχτηκαν: '+d.entities;
  }catch(e){document.getElementById('info').textContent='Σφάλμα: '+e;}
}
refresh(); setInterval(refresh, 2000);
</script></body></html>"""


class WebHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.rstrip("/").endswith("api/topics"):
            with lock:
                rows = [dict(topic=t, **v) for t, v in topics.items()]
            # Ταξινόμηση: πρώτα ανά πηγή, μετά ανά topic
            rows.sort(key=lambda r: (r["source"], r["topic"]))
            body = json.dumps({
                "scan_topic": SCAN_TOPIC,
                "entities": len(announced),
                "topics": rows,
            }).encode()
            ctype = "application/json"
        else:
            body = PAGE.encode()
            ctype = "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # να μη γεμίζει το Log με κάθε αίτημα του browser


# ---------------------------------------------------------------------
#  7. Εκκίνηση
# ---------------------------------------------------------------------
def main():
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="mqtt-scanner-addon",
    )
    if MQTT_USER:
        client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    # connect_async + loop_start: το MQTT τρέχει σε δικό του νήμα και
    # ξανασυνδέεται μόνο του αν πέσει ο broker.
    client.connect_async(MQTT_HOST, MQTT_PORT)
    client.loop_start()

    # Ο web server τρέχει στο κύριο νήμα μέχρι να πατηθεί "Stop".
    log(f"[web] Web UI στη θύρα {WEB_PORT}")
    ThreadingHTTPServer(("0.0.0.0", WEB_PORT), WebHandler).serve_forever()


if __name__ == "__main__":
    main()
