"""Connexion MQTT : réception de l'état de l'ESP32, publication des commandes."""
import json
import logging
import uuid

import paho.mqtt.client as mqtt

from ..config import settings
from ..constants import DEVICES, T_STATE, T_STATUS
from ..store import Store, store

log = logging.getLogger("greenbot.mqtt")


class MqttService:
    def __init__(self, store: Store) -> None:
        self._store = store
        self._client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id=f"greenbot-api-{uuid.uuid4().hex[:6]}"
        )
        if settings.mqtt_user:
            self._client.username_pw_set(settings.mqtt_user, settings.mqtt_pass)
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

    # --- cycle de vie
    def start(self) -> None:
        self._client.connect_async(settings.mqtt_host, settings.mqtt_port, keepalive=30)
        self._client.loop_start()

    def stop(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()

    @property
    def connected(self) -> bool:
        return self._client.is_connected()

    # --- publication
    def publish_command(self, device: str, on: bool) -> bool:
        info = self._client.publish(DEVICES[device]["topic"], "ON" if on else "OFF", qos=1)
        return info.rc == mqtt.MQTT_ERR_SUCCESS

    # --- callbacks (thread paho)
    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        log.info("MQTT connecté (%s)", reason_code)
        client.subscribe([(T_STATE, 1), (T_STATUS, 1)])

    def _on_message(self, client, userdata, msg):
        payload = msg.payload.decode(errors="ignore").strip()
        if msg.topic == T_STATUS:
            self._store.online = payload == "online"
            log.info("ESP32 %s", payload)
        elif msg.topic == T_STATE:
            try:
                self._store.update_from_mqtt(json.loads(payload))
            except json.JSONDecodeError:
                log.warning("JSON invalide sur %s", T_STATE)


mqtt_service = MqttService(store)
