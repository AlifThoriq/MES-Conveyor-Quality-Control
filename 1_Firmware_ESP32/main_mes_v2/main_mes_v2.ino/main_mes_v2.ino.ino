#include <WiFi.h>
#include <PubSubClient.h>
#include <ESP32Servo.h>

// ==========================================
// 1. KONFIGURASI WIFI & MQTT
// ==========================================
const char* ssid = "63prknykn";
const char* password = "Knykn063";

const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;

const char* topic_control = "polman/mes/control";
const char* topic_monitor = "polman/mes/data";

WiFiClient espClient;
PubSubClient client(espClient);

// ==========================================
// 2. PIN & KONFIGURASI SENSOR
// ==========================================
#define PIN_SERVO 14

// IR ACTIVE LOW
#define PIN_IR_PINK 18 
#define PIN_IR_BLUE 5  

Servo myServo;

// Variabel Counter
int countPink = 0;
int countBlue = 0;

// Variabel Status Sebelumnya
int lastStatePink = HIGH;
int lastStateBlue = HIGH;

// ==========================================
// FUNGSI: CEK LOW YANG STABIL (Anti-Noise)
// ==========================================
bool isObjectDetected(int pin) {
  int stableLow = 0;
  for (int i = 0; i < 10; i++) {    
    if (digitalRead(pin) == LOW) stableLow++;
    delay(3);
  }
  return (stableLow > 7); // Harus minimal 70% LOW
}

// ==========================================
// 3. LOGIKA SERVO (CALLBACK)
// ==========================================
void callback(char* topic, byte* payload, unsigned int length) {
  String message = "";
  for (int i = 0; i < length; i++) message += (char)payload[i];
  message.trim();

  Serial.print("📥 CMD: "); Serial.println(message);

  if (message.equalsIgnoreCase("Pink")) {
    myServo.write(120);
  } 
  else if (message.equalsIgnoreCase("Biru")) {
    myServo.write(50);
  }
}

// ==========================================
// 4. SETUP
// ==========================================
void setup() {
  Serial.begin(115200);

  myServo.attach(PIN_SERVO);
  myServo.write(90);

  // Gunakan INPUT biasa (Bukan PULLUP)
  pinMode(PIN_IR_PINK, INPUT);
  pinMode(PIN_IR_BLUE, INPUT);

  // Baca status awal
  lastStatePink = digitalRead(PIN_IR_PINK);
  lastStateBlue = digitalRead(PIN_IR_BLUE);

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500); Serial.print(".");
  }
  Serial.println("\n✅ WiFi Connected");

  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

// ==========================================
// 5. LOOP UTAMA
// ==========================================
void loop() {
  if (!client.connected()) reconnect();
  client.loop();

  // ============================================================
  // SENSOR PINK (EDGE DETECTION + ANTI Floating)
  // ============================================================
  bool pinkDetected = isObjectDetected(PIN_IR_PINK);

  if (lastStatePink == HIGH && pinkDetected == true) {
    countPink++;
    Serial.println("📦 PINK Detected! Total: " + String(countPink));
    kirimDataKeLaptop();
  }
  lastStatePink = pinkDetected ? LOW : HIGH;

  // ============================================================
  // SENSOR BLUE
  // ============================================================
  bool blueDetected = isObjectDetected(PIN_IR_BLUE);

  if (lastStateBlue == HIGH && blueDetected == true) {
    countBlue++;
    Serial.println("📦 BLUE Detected! Total: " + String(countBlue));
    kirimDataKeLaptop();
  }
  lastStateBlue = blueDetected ? LOW : HIGH;
}

// Kirim Data ke Laptop
void kirimDataKeLaptop() {
  String payload = "{\"pink\": " + String(countPink) + ", \"biru\": " + String(countBlue) + "}";
  client.publish(topic_monitor, payload.c_str());
}

// Reconnect MQTT
void reconnect() {
  while (!client.connected()) {
    if (client.connect(("ESP32-" + String(random(0xffff), HEX)).c_str())) {
      Serial.println("MQTT Connected!");
      client.subscribe(topic_control);
    } else {
      Serial.print(".");
      delay(1000);
    }
  }
}