import os
import time
import sys

# --- 1. CEK LIBRARY ---
print("🔄 [1/5] Memuat Library...")
try:
    import cv2
    from ultralytics import YOLO
    import paho.mqtt.client as mqtt
    print("✅ Library Aman!")
except ImportError as e:
    print(f"❌ ERROR LIBRARY: {e}")
    print("👉 Ketik: pip install paho-mqtt ultralytics opencv-python")
    sys.exit()

# ==========================================
# KONFIGURASI
# ==========================================
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT   = 1883
MQTT_TOPIC  = "polman/mes/control"

MODEL_PATH   = "models/best.pt" 
CAMERA_INDEX = "http://192.168.1.119:4747/video"  # 0=Webcam, 1=DroidCam (Coba ganti2 kalau gelap)

# ==========================================
# FUNGSI PENGIRIMAN TAG
# ==========================================
def kirim_mqtt(client, label_asli):
    # label_asli contohnya: "Kotak_Merah", "Segitiga_Biru"
    # Kita harus ubah jadi TAG simpel: "KOTAK" atau "SEGITIGA"
    
    pesan_final = ""
    label_upper = label_asli.upper()

    if "KOTAK" in label_upper:
        pesan_final = "KOTAK"
    elif "SEGITIGA" in label_upper:
        pesan_final = "SEGITIGA"
    
    # Kalau pesan valid, kirim!
    if pesan_final != "":
        try:
            client.publish(MQTT_TOPIC, pesan_final)
            print(f"🚀 MQTT KIRIM [{MQTT_TOPIC}] -> {pesan_final}")
            return True
        except Exception as e:
            print(f"⚠️ Gagal Kirim MQTT: {e}")
            return False
    return False

# ==========================================
# MAIN PROGRAM
# ==========================================
print("\n🔄 [2/5] Cek File Model...")
if not os.path.exists(MODEL_PATH):
    print(f"❌ ERROR: File '{MODEL_PATH}' TIDAK DITEMUKAN!")
    print(f"👉 Pastikan file best.pt ada di dalam folder: {os.getcwd()}\\models")
    sys.exit()
else:
    print(f"✅ File Model Ditemukan: {MODEL_PATH}")

print("\n🔄 [3/5] Setup MQTT...")
try:
    # Update Syntax Paho MQTT v2.0
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_start() # Jalankan background process MQTT
    print(f"✅ Terhubung ke Broker: {MQTT_BROKER}")
except Exception as e:
    print(f"❌ GAGAL KONEK MQTT: {e}")
    print("👉 Pastikan ada internet!")
    sys.exit()

print("\n🔄 [4/5] Loading AI (YOLO)...")
try:
    model = YOLO(MODEL_PATH)
    print("✅ Model AI Siap!")
    print(f"📋 Class List: {model.names}")
except Exception as e:
    print(f"❌ Model Error: {e}")
    sys.exit()

print("\n🔄 [5/5] Buka Kamera...")
cap = cv2.VideoCapture(CAMERA_INDEX)

if not cap.isOpened():
    print(f"❌ GAGAL BUKA KAMERA INDEX {CAMERA_INDEX}")
    print("👉 Coba ganti CAMERA_INDEX jadi 0 atau 2")
    sys.exit()

print("\n📷 SYSTEM START! Tekan 'q' di jendela kamera untuk keluar.")
print("-------------------------------------------------------")

last_send_time = 0
delay_send = 3.0 # Detik

while True:
    ret, frame = cap.read()
    if not ret:
        print("❌ Kamera Putus/Error!")
        break

    # Deteksi
    results = model(frame, stream=True, conf=0.6)

    for r in results:
        boxes = r.boxes
        for box in boxes:
            # Ambil Data
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            class_name = model.names[cls_id] # "Kotak_Merah", dll

            # Visualisasi
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            # Warna Warni
            if "KOTAK" in class_name.upper(): color = (0,0,255) # Merah
            elif "SEGITIGA" in class_name.upper(): color = (255,0,0) # Biru
            else: color = (0,255,0)

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, f"{class_name} {conf:.2f}", (x1, y1-10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # LOGIC KIRIM (Setiap 3 Detik)
            if time.time() - last_send_time > delay_send:
                # Panggil Fungsi Kirim di atas
                berhasil = kirim_mqtt(client, class_name)
                if berhasil:
                    last_send_time = time.time()

    cv2.imshow("MES MQTT SYSTEM", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
client.loop_stop()
print("Sistem Berhenti.")