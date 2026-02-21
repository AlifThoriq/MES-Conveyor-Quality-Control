import cv2
from ultralytics import YOLO
import serial
import time

# ==========================================
# 1. SETUP KONEKSI KE ESP32
# ==========================================
try:
    # GANTI 'COM3' DENGAN PORT USB KAMU!
    # Windows: 'COM3', 'COM4', dll.
    # Mac/Linux: '/dev/ttyUSB0' dsb.
    ser = serial.Serial('COM3', 115200, timeout=1)
    time.sleep(2) # Tunggu ESP32 restart
    print("✅ BERHASIL TERHUBUNG KE ESP32")
except:
    print("❌ GAGAL KONEK SERIAL! (Cek kabel atau nama COM)")
    ser = None

# ==========================================
# 2. LOAD MODEL CUSTOM KAMU
# ==========================================
# PENTING: Arahkan ke file best.pt yang kamu download dari Colab
# Kalau file best.pt ada di sebelah file python ini, cukup tulis "best.pt"
try:
    model = YOLO("models/best.pt") 
    print("✅ Model AI Berhasil Dimuat!")
except:
    print("❌ File best.pt tidak ditemukan! Cek folder models.")
    exit()

# Buka Kamera (0 = Laptop, 1 = DroidCam/USB Eksternal)
cap = cv2.VideoCapture(0)

# Variabel Timer (Supaya tidak spamming data ke ESP32)
last_send_time = 0
delay_send = 2.0 # Kirim data maksimal setiap 2 detik

print("📷 Memulai Kamera... Tekan 'q' untuk keluar.")

while True:
    ret, frame = cap.read()
    if not ret: 
        print("Gagal membaca kamera")
        break

    # Lakukan Deteksi
    results = model(frame, stream=True)

    for r in results:
        boxes = r.boxes
        for box in boxes:
            # --- 1. AMBIL DATA DETEKSI ---
            # Karena kamu sudah melabeli dengan nama "Kotak_Merah", "Segitiga_Biru"
            # Maka class_name ini isinya sudah lengkap!
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            class_name = model.names[cls_id] # Contoh output: "Kotak_Merah"
            
            # --- 2. GAMBAR DI LAYAR ---
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            # Warna kotak garis (Hijau)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Tulisan di atas kotak (Nama Benda + Akurasi)
            label = f"{class_name} {conf:.2f}"
            cv2.putText(frame, label, (x1, y1 - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

            # --- 3. KIRIM KE ESP32 ---
            # Syarat: Yakin di atas 60% (0.6) DAN Waktu jeda sudah lewat
            if conf > 0.6 and (time.time() - last_send_time > delay_send):
                
                # Ubah nama jadi HURUF KAPITAL semua biar ESP32 gampang bacanya
                # Contoh: "Kotak_Merah" -> "KOTAK_MERAH"
                msg_to_send = f"{class_name.upper()}\n"
                
                # LOGIKA KHUSUS (Mapping nama jika perlu)
                # Jaga-jaga kalau di Roboflow namanya "Segitiga" tapi di ESP32 maunya "TABUNG"
                # if "SEGITIGA" in msg_to_send:
                #     msg_to_send = msg_to_send.replace("SEGITIGA", "TABUNG")

                if ser:
                    ser.write(msg_to_send.encode())
                    print(f"📤 MENGIRIM KE ESP32: {msg_to_send.strip()}")
                    last_send_time = time.time()
                else:
                    print(f"🔍 Terdeteksi (Simulasi): {msg_to_send.strip()}")

    cv2.imshow("MES AI VISION SYSTEM", frame)
    
    # Tekan 'q' untuk stop
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
if ser: ser.close()