/*
  GreenBot - ESP32 + MQTT (broker Mosquitto local)
  Version : lampe SANS relais (LED / lampe basse tension commandée par GPIO ou transistor)

  Topics :
    greenbot/cmd/light   <- "ON" | "OFF"
    greenbot/cmd/fan     <- "ON" | "OFF"
    greenbot/cmd/pump    <- "ON" | "OFF"
    greenbot/state       -> {"temp":24.5,"hum":60.2,"soil":48,"light":false,"fan":false,"fanSpeed":100,"pump":false}
                            (retenu, publié toutes les 3 s et à chaque changement)
    greenbot/status      -> "online" | "offline" (dernière volonté du broker)

  Bibliothèques à installer :
    - "PubSubClient" (Nick O'Leary)
    - "DHT sensor library" (Adafruit)
    - "Adafruit Unified Sensor"

  Montage de la lampe (sans relais) :
    GPIO16 --[220 ohms]--> anode LED (patte longue) ; cathode --> GND
    (pour une lampe 5 V / 12 V : GPIO16 --[1 kohm]--> base d'un transistor ou grille d'un MOSFET niveau logique,
     masses reliées ensemble, la lampe a sa propre alimentation)
*/

#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

// ---------- À MODIFIER ----------
const char* WIFI_SSID = "Mohamed 1";
const char* WIFI_PASS = "11111111";

// IP de ton PC (celui qui fait tourner Mosquitto) sur le réseau local
const char* mqtt_server = "10.159.183.181";
const uint16_t MQTT_PORT = 1883;
const char* MQTT_USER = "";     // laisse vide si allow_anonymous true
const char* MQTT_PASS = "";

#define PIN_DHT   4
#define PIN_LAMP  16
#define PIN_FAN   17
#define PIN_PUMP  18
#define PIN_SOIL  34     // sortie analogique (AOUT) du capteur d'humidité du sol
                         // GPIO34 = ADC1, utilisable avec le WiFi

// Calibration du capteur : valeurs brutes lues dans l'air (sec) et dans l'eau (mouillé).
#define SOIL_DRY  3300
#define SOIL_WET  1400

// Polarité de chaque sortie : true = niveau HIGH (3,3 V) quand l'équipement est allumé
#define LAMP_ACTIVE_HIGH true    // lampe/LED directe ou via transistor : HIGH = allumée
#define FAN_ACTIVE_HIGH  false   // module relais actif à l'état bas
#define PUMP_ACTIVE_HIGH false   // module relais actif à l'état bas

const unsigned long PUMP_MAX_MS = 300000UL;   // sécurité : pompe coupée après 300 s (5 min)
// --------------------------------

const char* T_CMD_LIGHT = "greenbot/cmd/light";
const char* T_CMD_FAN   = "greenbot/cmd/fan";
const char* T_CMD_PUMP  = "greenbot/cmd/pump";
const char* T_STATE     = "greenbot/state";
const char* T_STATUS    = "greenbot/status";

WiFiClient wifi;
PubSubClient mqtt(wifi);
DHT dht(PIN_DHT, DHT22);

bool lampOn = false, fanOn = false, pumpOn = false;
unsigned long pumpStart = 0;
float temp = NAN, hum = NAN, soil = NAN;
unsigned long lastRead = 0, lastPublish = 0, lastMqttTry = 0, lastWifiTry = 0;

// Niveau logique à appliquer sur la broche selon l'état voulu et la polarité
int levelFor(bool on, bool activeHigh) {
  return (on == activeHigh) ? HIGH : LOW;
}

void writeOut(int pin, bool on, bool activeHigh) {
  digitalWrite(pin, levelFor(on, activeHigh));
}

// Fixe le niveau AVANT de passer la broche en sortie (pas d'impulsion au démarrage)
void initOutput(int pin, bool activeHigh) {
  digitalWrite(pin, levelFor(false, activeHigh));   // état éteint
  pinMode(pin, OUTPUT);
}

void applyOutputs() {
  writeOut(PIN_LAMP, lampOn, LAMP_ACTIVE_HIGH);
  writeOut(PIN_FAN,  fanOn,  FAN_ACTIVE_HIGH);
  writeOut(PIN_PUMP, pumpOn, PUMP_ACTIVE_HIGH);
}

int readSoilRaw() {
  long sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += analogRead(PIN_SOIL);
    delay(5);
  }
  return sum / 10;
}

float soilPercent(int raw) {
  float p = (float)(SOIL_DRY - raw) * 100.0f / (float)(SOIL_DRY - SOIL_WET);
  return constrain(p, 0.0f, 100.0f);
}

void publishState() {
  String j = "{";
  if (!isnan(temp)) j += "\"temp\":" + String(temp, 1) + ",";
  if (!isnan(hum))  j += "\"hum\":"  + String(hum, 1)  + ",";
  if (!isnan(soil)) j += "\"soil\":" + String(soil, 0) + ",";
  j += "\"light\":"    + String(lampOn ? "true" : "false") + ",";
  j += "\"fan\":"      + String(fanOn  ? "true" : "false") + ",";
  j += "\"fanSpeed\":100,";
  j += "\"pump\":"     + String(pumpOn ? "true" : "false") + "}";
  mqtt.publish(T_STATE, j.c_str(), true);   // true = retenu
  lastPublish = millis();
}

bool parseOn(const String& p) {
  String s = p;
  s.trim();
  s.toUpperCase();
  return (s == "ON" || s == "1" || s == "TRUE");
}

void onMessage(char* topic, byte* payload, unsigned int len) {
  String msg;
  for (unsigned int i = 0; i < len; i++) msg += (char)payload[i];
  bool on = parseOn(msg);
  String t = String(topic);

  if (t == T_CMD_LIGHT) {
    lampOn = on;
  } else if (t == T_CMD_FAN) {
    fanOn = on;
  } else if (t == T_CMD_PUMP) {
    if (on && !pumpOn) pumpStart = millis();
    pumpOn = on;
  } else {
    return;
  }
  applyOutputs();
  Serial.printf("%s -> %s\n", topic, on ? "ON" : "OFF");
  publishState();
}

void connectWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("WiFi");
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) {
    delay(400);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("\nIP ESP32 = ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\nÉchec WiFi, nouvel essai plus tard.");
  }
}

bool connectMqtt() {
  String clientId = "greenbot-" + String((uint32_t)ESP.getEfuseMac(), HEX);
  bool ok;
  if (strlen(MQTT_USER) > 0)
    ok = mqtt.connect(clientId.c_str(), MQTT_USER, MQTT_PASS, T_STATUS, 0, true, "offline");
  else
    ok = mqtt.connect(clientId.c_str(), T_STATUS, 0, true, "offline");

  if (ok) {
    Serial.println("MQTT connecté");
    mqtt.subscribe(T_CMD_LIGHT);
    mqtt.subscribe(T_CMD_FAN);
    mqtt.subscribe(T_CMD_PUMP);
    mqtt.publish(T_STATUS, "online", true);
    publishState();
  } else {
    Serial.printf("MQTT échec, rc=%d\n", mqtt.state());
  }
  return ok;
}

void setup() {
  Serial.begin(115200);

  // Tout éteint au démarrage, avec la bonne polarité pour chaque sortie
  initOutput(PIN_LAMP, LAMP_ACTIVE_HIGH);
  initOutput(PIN_FAN,  FAN_ACTIVE_HIGH);
  initOutput(PIN_PUMP, PUMP_ACTIVE_HIGH);

  analogReadResolution(12);
  analogSetPinAttenuation(PIN_SOIL, ADC_11db);   // plage 0 - 3,3 V

  dht.begin();
  connectWifi();

  mqtt.setServer(mqtt_server, MQTT_PORT);
  mqtt.setCallback(onMessage);
  mqtt.setBufferSize(512);
}

void loop() {
  // Gestion WiFi
  if (WiFi.status() != WL_CONNECTED) {
    if (millis() - lastWifiTry > 10000) {
      lastWifiTry = millis();
      WiFi.disconnect();
      WiFi.begin(WIFI_SSID, WIFI_PASS);
    }
  } else {
    // Gestion MQTT (reconnexion non bloquante)
    if (!mqtt.connected()) {
      if (millis() - lastMqttTry > 5000) {
        lastMqttTry = millis();
        connectMqtt();
      }
    } else {
      mqtt.loop();
    }
  }

  // Lecture des capteurs (toutes les 2,5 s)
  if (millis() - lastRead > 2500) {
    lastRead = millis();
    float t = dht.readTemperature();
    float h = dht.readHumidity();
    if (!isnan(t)) temp = t;
    if (!isnan(h)) hum = h;
    if (isnan(t) || isnan(h)) Serial.println("DHT22 : lecture échouée");

    int raw = readSoilRaw();
    soil = soilPercent(raw);
    Serial.printf("Sol : brut=%d -> %.0f %%\n", raw, soil);
  }

  // Publication périodique de l'état (toutes les 3 s)
  if (mqtt.connected() && millis() - lastPublish > 3000) {
    publishState();
  }

  // Sécurité anti-débordement de la pompe
  if (pumpOn && millis() - pumpStart > PUMP_MAX_MS) {
    pumpOn = false;
    applyOutputs();
    Serial.println("Pompe coupée (limite de durée)");
    if (mqtt.connected()) publishState();
  }
}