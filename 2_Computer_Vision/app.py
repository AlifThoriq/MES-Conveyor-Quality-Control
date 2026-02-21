from flask import Flask, render_template, Response
import cv2
from ultralytics import YOLO
import paho.mqtt.client as mqtt
import time
import os

app = Flask(__name__)

# ==========================================
# 1. KONFIGURASI KAMERA & RESOLUSI
# ==========================================
CAMERA_SOURCE = "http://192.168.254.36:4747/video"    # 0 = Webcam, 1 = DroidCam

# --- [BAGIAN INI YANG BISA KAMU GANTI-GANTI] ---
# Semakin kecil angka = Semakin cepat (tidak lag)
# Semakin besar angka = Gambar makin tajam tapi berat
FRAME_WIDTH  = 320   # Lebar Video (Coba: 640, 320, atau 160)
FRAME_HEIGHT = 240   # Tinggi Video (Coba: 480, 240, atau 120)

SKIP_FRAMES  = 4     # AI cuma mikir tiap 4 frame sekali (Hemat berat)
# -----------------------------------------------

MQTT_BROKER = "broker.hivemq.com"
MQTT_TOPIC  = "polman/mes/control"
MODEL_PATH  = "models/best.pt"

# ==========================================
# 2. SETUP (Sama seperti sebelumnya)
# ==========================================
print(f"🚀 Memulai System dengan Resolusi {FRAME_WIDTH}x{FRAME_HEIGHT}...")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
try:
    client.connect(MQTT_BROKER, 1883, 60)
    client.loop_start()
    print("✅ MQTT Terhubung")
except:
    print("❌ Gagal Konek MQTT")

if os.path.exists(MODEL_PATH):
    model = YOLO(MODEL_PATH)
    print("✅ Model AI Siap")
else:
    print("❌ Model Tidak Ditemukan!")
    exit()

# ==========================================
# 3. STREAMING LOGIC
# ==========================================
def generate_frames():
    cap = cv2.VideoCapture(CAMERA_SOURCE)
    
    # Paksa kamera ikut resolusi kita (biar ringan dari sumbernya)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    
    last_send_time = 0
    frame_count = 0
    last_boxes = [] 
    
    while True:
        success, frame = cap.read()
        if not success:
            break
        
        # RESIZE PAKSA (Jaga-jaga kalau kamera bandel tetap kasih HD)
        # Ini memastikan gambar yang diolah benar-benar kecil
        frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
        
        # LOGIC SKIP FRAME (Biar gak panas laptopnya)
        if frame_count % SKIP_FRAMES == 0:
            
            # AI bekerja disini (conf=0.6 artinya harus yakin 60%)
            results = model(frame, stream=True, conf=0.6, verbose=False)
            
            last_boxes = [] # Reset memori kotak
            msg_mqtt = ""
            current_time = time.time()

            for r in results:
                boxes = r.boxes
                for box in boxes:
                    cls_id = int(box.cls[0])
                    class_name = model.names[cls_id]
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    
                    # Filter Warna & Pesan
                    color = (0, 255, 0)
                    if "MERAH" in class_name.upper():
                        msg_mqtt = "MERAH"
                        color = (0, 0, 255)
                    elif "BIRU" in class_name.upper():
                        msg_mqtt = "BIRU"
                        color = (255, 0, 0)

                    # Simpan data kotak ke memori
                    last_boxes.append({
                        "coords": (x1, y1, x2, y2),
                        "color": color,
                        "label": f"{msg_mqtt}"
                    })

                    # Kirim MQTT (Jeda 2 detik)
                    if msg_mqtt != "" and (current_time - last_send_time > 2.0):
                        client.publish(MQTT_TOPIC, msg_mqtt)
                        print(f"📡 KIRIM: {msg_mqtt} (Res: {FRAME_WIDTH}x{FRAME_HEIGHT})")
                        last_send_time = current_time

        # GAMBAR ULANG KOTAK (Biar gak kedap-kedip pas skip frame)
        for box in last_boxes:
            x1, y1, x2, y2 = box["coords"]
            cv2.rectangle(frame, (x1, y1), (x2, y2), box["color"], 2)
            # Font diperkecil dikit biar muat di layar kecil
            cv2.putText(frame, box["label"], (x1, y1-5), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, box["color"], 1)

        frame_count += 1
        
        # Kompresi JPG (Quality 60% biar makin ngebut streamingnya)
        ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 60])
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

# ==========================================
# 4. WEB SERVER
# ==========================================
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)