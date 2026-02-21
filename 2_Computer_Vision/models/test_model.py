import cv2
from ultralytics import YOLO
import time

# ==========================================
# KONFIGURASI KAMERA DROIDCAM
# ==========================================
# Ganti angka ini sampai kamera HP kamu muncul:
# 0 = Biasanya Webcam Laptop
# 1 = Biasanya DroidCam (Coba ini dulu!)
# 2 = Kadang DroidCam masuk sini kalau ada banyak kamera
CAMERA_SOURCE = 0

# Nama file model kamu
MODEL_PATH = "best.pt" 

# ==========================================
# LOAD MODEL
# ==========================================
print("⏳ Sedang memuat model AI...")
try:
    model = YOLO(MODEL_PATH)
    print(f"✅ Berhasil memuat model: {MODEL_PATH}")
    print("📋 Class yang dikenali:", model.names)
except Exception as e:
    print(f"❌ ERROR: File '{MODEL_PATH}' gak ketemu! Cek lagi foldernya.")
    exit()

# ==========================================
# BUKA KAMERA
# ==========================================
print(f"📷 Mencoba membuka kamera index {CAMERA_SOURCE}...")
cap = cv2.VideoCapture(CAMERA_SOURCE)

# Cek apakah kamera berhasil dibuka
if not cap.isOpened():
    print(f"❌ GAGAL BUKA KAMERA {CAMERA_SOURCE}!")
    print("👉 Tips: Coba ganti CAMERA_SOURCE jadi 0 atau 2.")
    print("👉 Tips: Pastikan aplikasi DroidCam di Laptop sudah di-START.")
    exit()

print("✅ Kamera Terbuka! Arahkan ke barang...")
print("⌨️  Tekan 'q' untuk keluar.")

# ==========================================
# LOOP DETEKSI
# ==========================================
while True:
    ret, frame = cap.read()
    if not ret:
        print("Gagal membaca frame (Kamera mungkin putus).")
        break

    # Deteksi
    results = model(frame, stream=True, conf=0.5)

    for r in results:
        boxes = r.boxes
        for box in boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            class_name = model.names[cls_id]

            # Warna Warni Biar Keren
            color = (0, 255, 0) # Hijau Default
            if "MERAH" in class_name.upper(): color = (0, 0, 255) # Merah (BGR)
            if "BIRU" in class_name.upper():  color = (255, 0, 0) # Biru (BGR)

            # Gambar Kotak & Teks
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            label = f"{class_name} {conf:.2f}"
            cv2.putText(frame, label, (x1, y1 - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    cv2.imshow("TESTING YOLO - DROIDCAM", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()