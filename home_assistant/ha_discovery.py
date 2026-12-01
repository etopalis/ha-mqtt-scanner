# Δημοσιεύει (retained) τα μηνύματα MQTT Discovery για τις οντότητες του project.
# Χρήση: python ha_discovery.py <host> <user> <pass>        (προσθήκη)
#        python ha_discovery.py <host> <user> <pass> remove (αφαίρεση)
import sys, json, time
import paho.mqtt.client as m
host, user, pw = sys.argv[1:4]
remove = len(sys.argv) > 4 and sys.argv[4] == "remove"
DEV = {
  "gw":   {"identifiers": ["thesis_nodeb"], "name": "Thesis Node B", "manufacturer": "Thesis", "model": "ESP32-C6 gateway"},
  "lora": {"identifiers": ["thesis_lora"], "name": "Thesis LoRa", "manufacturer": "Thesis", "model": "SX1278 433 MHz", "via_device": "thesis_nodeb"},
  "zb":   {"identifiers": ["thesis_zigbee"], "name": "Thesis Zigbee", "manufacturer": "Thesis", "model": "ESP32-C6 802.15.4", "via_device": "thesis_nodeb"},
}
E = [
 ("binary_sensor","gw","online","Online",{"state_topic":"home/nodeB/online","payload_on":"online","payload_off":"offline","device_class":"connectivity"}),
 ("sensor","lora","water_pct","Water level",{"state_topic":"home/lora/water","value_template":"{{ value_json.pct }}","unit_of_measurement":"%","state_class":"measurement","icon":"mdi:water-percent"}),
 ("sensor","lora","water_raw","Water raw",{"state_topic":"home/lora/water","value_template":"{{ value_json.raw }}","state_class":"measurement","icon":"mdi:water"}),
 ("sensor","lora","rssi","RSSI",{"state_topic":"home/lora/water","value_template":"{{ value_json.rssi }}","unit_of_measurement":"dBm","device_class":"signal_strength","state_class":"measurement"}),
 ("sensor","lora","snr","SNR",{"state_topic":"home/lora/water","value_template":"{{ value_json.snr }}","unit_of_measurement":"dB","state_class":"measurement","icon":"mdi:signal"}),
 ("binary_sensor","lora","led","LED",{"state_topic":"home/lora/led","value_template":"{{ value_json.led }}","payload_on":"ON","payload_off":"OFF","icon":"mdi:led-on"}),
 ("binary_sensor","zb","flame","Flame",{"state_topic":"home/zigbee/flame","value_template":"{{ value_json.state }}","payload_on":"FIRE","payload_off":"OK","device_class":"safety","icon":"mdi:fire"}),
 ("binary_sensor","zb","led","LED",{"state_topic":"home/zigbee/led","value_template":"{{ value_json.led }}","payload_on":"ON","payload_off":"OFF","icon":"mdi:led-on"}),
 ("sensor","zb","rgb","RGB color",{"state_topic":"home/zigbee/rgb","value_template":"{{ '#%02x%02x%02x' | format(value_json.r, value_json.g, value_json.b) }}","icon":"mdi:palette"}),
]
c = m.Client(m.CallbackAPIVersion.VERSION2, client_id="thesis-discovery")
c.username_pw_set(user, pw); c.connect(host, 1883, 10); c.loop_start()
for comp, dev, key, name, cfg in E:
    uid = f"thesis_{dev}_{key}"
    topic = f"homeassistant/{comp}/thesis/{dev}_{key}/config"
    payload = "" if remove else json.dumps({**cfg, "name": name, "unique_id": uid,
        "default_entity_id": f"{comp}.{uid}", "device": DEV[dev],
        "origin": {"name": "thesis-lora-zigbee"}}, ensure_ascii=False)
    c.publish(topic, payload, qos=1, retain=True).wait_for_publish(5)
    print(("removed " if remove else "published ") + topic)
time.sleep(1); c.loop_stop(); c.disconnect()
