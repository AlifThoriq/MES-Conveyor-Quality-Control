import tkinter as tk
from tkinter import font
import paho.mqtt.client as mqtt
import json
import threading

# ==========================================
# KONFIGURASI
# ==========================================
MQTT_BROKER = "broker.hivemq.com"
MQTT_TOPIC  = "polman/mes/data" # Topik khusus nerima data counter

# Variabel Global
jumlah_pink = 0
jumlah_biru = 0

# ==========================================
# LOGIC MQTT
# ==========================================
def on_message(client, userdata, msg):
    global jumlah_pink, jumlah_biru
    try:
        # Terima Data JSON dari ESP32
        payload = msg.payload.decode("utf-8")
        print(f"📥 Data Masuk: {payload}")
        
        data = json.loads(payload)
        
        # Update Variabel
        jumlah_pink = data.get("pink", 0)
        jumlah_biru = data.get("biru", 0)
        
        # Update Layar
        update_gui()
        
    except Exception as e:
        print(f"Error baca data: {e}")

def start_mqtt():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_message = on_message
    client.connect(MQTT_BROKER, 1883, 60)
    client.subscribe(MQTT_TOPIC)
    print("✅ Dashboard Siap! Menunggu data...")
    client.loop_forever()

# ==========================================
# GUI (TAMPILAN VISUAL)
# ==========================================
def update_gui():
    lbl_pink.config(text=str(jumlah_pink))
    lbl_biru.config(text=str(jumlah_biru))

# Setup Jendela
root = tk.Tk()
root.title("DASHBOARD MONITORING GUDANG")
root.geometry("700x500")
root.configure(bg="#2c3e50")

# Judul
font_judul = font.Font(family="Helvetica", size=24, weight="bold")
tk.Label(root, text="MONITORING HASIL SORTIR", font=font_judul, bg="#2c3e50", fg="#ecf0f1").pack(pady=30)

# Container Kotak
frame_main = tk.Frame(root, bg="#2c3e50")
frame_main.pack(expand=True)

# --- KOTAK PINK ---
frame_pink = tk.Frame(frame_main, bg="#E91E63", width=250, height=250)
frame_pink.pack(side=tk.LEFT, padx=30)
frame_pink.pack_propagate(False)

tk.Label(frame_pink, text="BARANG PINK", font=("Arial", 16, "bold"), bg="#E91E63", fg="white").pack(pady=20)
lbl_pink = tk.Label(frame_pink, text="0", font=("Arial", 80, "bold"), bg="#E91E63", fg="white")
lbl_pink.pack(expand=True)

# --- KOTAK BIRU ---
frame_biru = tk.Frame(frame_main, bg="#2196F3", width=250, height=250)
frame_biru.pack(side=tk.LEFT, padx=30)
frame_biru.pack_propagate(False)

tk.Label(frame_biru, text="BARANG BIRU", font=("Arial", 16, "bold"), bg="#2196F3", fg="white").pack(pady=20)
lbl_biru = tk.Label(frame_biru, text="0", font=("Arial", 80, "bold"), bg="#2196F3", fg="white")
lbl_biru.pack(expand=True)

# Jalankan MQTT di background biar aplikasi gak macet
t = threading.Thread(target=start_mqtt)
t.daemon = True
t.start()

# Jalankan Aplikasi
root.mainloop()