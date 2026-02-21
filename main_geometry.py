import cv2
import numpy as np
import serial
import time

# --- 1. SETUP SERIAL KE ESP32 ---
try:
    # Ganti COM sesuai port ESP32 kamu
    ser = serial.Serial('COM3', 115200, timeout=1)
    time.sleep(2)
    print("✅ Terhubung ke ESP32")
except:
    print("❌ Mode Simulasi (Tanpa ESP32)")
    ser = None

# --- 2. SETUP RANGE WARNA (HSV) ---
# Perlu dikalibrasi sesuai cahaya ruanganmu nanti
# Format: [H_min, S_min, V_min], [H_max, S_max, V_max]

# Warna BIRU
lower_blue = np.array([100, 150, 0])
upper_blue = np.array([140, 255, 255])

# Warna PINK (Magenta)
lower_pink = np.array([140, 100, 100])
upper_pink = np.array([170, 255, 255])

def detect_shape_and_color(frame, mask, color_name):
    # Cari kontur (garis tepi) pada warna tersebut
    contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    
    for cnt in contours:
        area = cv2.contourArea(cnt)
        
        # Filter noise: Abaikan benda kecil (titik-titik)
        if area > 2000: 
            # 1. Aproksimasi Bentuk (Menghitung Sudut)
            epsilon = 0.04 * cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, epsilon, True)
            corners = len(approx)
            
            x, y, w, h = cv2.boundingRect(approx)
            shape_name = "Unknown"
            
            # 2. Logika Penentuan Bentuk
            if corners == 3:
                shape_name = "SEGITIGA"
            elif corners == 4:
                # Cek rasio aspek biar tau kotak atau persegi panjang
                aspect_ratio = float(w)/h
                if 0.9 <= aspect_ratio <= 1.1:
                    shape_name = "KOTAK"
                else:
                    shape_name = "KOTAK" # Anggap sama dulu
            elif corners == 5:
                shape_name = "SEGITIGA" # Bentuk Rumah (Penta) anggap segitiga
            else:
                # Kalau bulat/banyak sudut, anggap lingkaran/tabung
                shape_name = "LINGKARAN" 

            # 3. Visualisasi (Gambar di Layar)
            cv2.drawContours(frame, [approx], 0, (0, 255, 0), 3)
            cv2.putText(frame, f"{shape_name} {color_name}", (x, y - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            return shape_name, color_name
            
    return None, None

# --- MAIN LOOP ---
cap = cv2.VideoCapture(0) # Kamera

last_sent = 0
delay_send = 3.0 # Kirim data tiap 3 detik biar gak spam

while True:
    _, frame = cap.read()
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # Buat Masking Warna
    mask_blue = cv2.inRange(hsv, lower_blue, upper_blue)
    mask_pink = cv2.inRange(hsv, lower_pink, upper_pink)
    
    # Bersihkan noise pada mask
    kernel = np.ones((5, 5), "uint8")
    mask_blue = cv2.dilate(mask_blue, kernel)
    mask_pink = cv2.dilate(mask_pink, kernel)

    # Deteksi
    shape1, color1 = detect_shape_and_color(frame, mask_blue, "BIRU")
    shape2, color2 = detect_shape_and_color(frame, mask_pink, "PINK")
    
    # Logika Pengiriman ke ESP32
    final_msg = ""
    
    # Prioritaskan apa yang terdeteksi
    if shape1 and (time.time() - last_sent > delay_send): # Ada Biru
        final_msg = f"{shape1}_{color1}\n" # Contoh: KOTAK_BIRU
    elif shape2 and (time.time() - last_sent > delay_send): # Ada Pink
        final_msg = f"{shape2}_{color2}\n" # Contoh: SEGITIGA_PINK

    if final_msg and ser:
        ser.write(final_msg.encode())
        print(f"📤 Mengirim ke ESP32: {final_msg.strip()}")
        last_sent = time.time()

    # Tampilkan layar
    cv2.imshow("MES Vision (Tanpa YOLO)", frame)
    # Tampilkan apa yang dilihat komputer (Hitam Putih)
    cv2.imshow("Mask Biru", mask_blue) 

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()