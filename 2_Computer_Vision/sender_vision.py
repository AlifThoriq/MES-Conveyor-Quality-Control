import cv2
from ultralytics import YOLO
import time
import paho.mqtt.client as mqtt
import os
import sys

# ==========================================
# 1. KONFIGURASI MQTT (PENGIRIM)
# ==========================================
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT   = 1883
MQTT_TOPIC  = "polman/mes/control" # Topik harus sama persis

# Load Model
MODEL_PATH   = "models/best.pt" 
CAMERA_INDEX = 1 # 0=Webcam, 1=DroidCam

# ==========================================
# 2. SETUP MQTT & AI
# ==========================================
print("🔄 [SENDER] Menghubungkan ke Broker MQTT...")
try:
    # Setup Paho MQTT v2
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_start()
    print("✅ [SENDER] Terhubung ke Internet!")
except Exception as e:
    print(f"❌ Error Koneksi: {e}")
    sys.exit()

if not os.path.exists(MODEL_PATH):
    print(f"❌ File {MODEL_PATH} tidak ditemukan!")
    sys.exit()

print("🔄 [SENDER] Loading AI...")
model = YOLO(MODEL_PATH)

# ==========================================
# 3. LOOP VISION
# ==========================================
cap = cv2.VideoCapture(CAMERA_INDEX)
last_send_time = 0
delay_send = 3.0 # Kirim tiap 3 detik

print("\n📷 KAMERA AKTIF. Arahkan ke barang...")

while True:
    ret, frame = cap.read()
    if not ret: break

    # Deteksi
    results = model(frame, stream=True, conf=0.6)

    for r in results:
        boxes = r.boxes
        for box in boxes:
            cls_id = int(box.cls[0])
            class_name = model.names[cls_id] # "Kotak_Merah", "Segitiga_Biru"
            
            # --- FILTER TAG ---
            pesan = ""
            color = (0,255,0)
            
            if "KOTAK" in class_name.upper():
                pesan = "KOTAK"
                color = (0,0,255) # Merah
            elif "SEGITIGA" in class_name.upper():
                pesan = "SEGITIGA"
                color = (255,0,0) # Biru

            # Gambar Kotak
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, class_name, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # --- KIRIM KE LAPTOP TEMAN ---
            if pesan != "" and (time.time() - last_send_time > delay_send):
                print(f"📡 MENGIRIM DATA: {pesan} ...")
                client.publish(MQTT_TOPIC, pesan)
                last_send_time = time.time()

    cv2.imshow("LAPTOP SENDER (AI)", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()
client.loop_stop()