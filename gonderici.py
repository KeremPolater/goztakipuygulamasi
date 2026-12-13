import os
import socket
import struct
import time
import urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# opentrack varsayılan UDP adresi ve portu
UDP_IP = "127.0.0.1"
UDP_PORT = 4242
MODEL_PATH = "face_landmarker.task"

# Hassasiyet çarpanları (Derece cinsinden maksimum dönüş açısı)
YAW_SENSITIVITY = 140.0    # Sağ - Sol dönüş açısı
PITCH_SENSITIVITY = 90.0   # Yukarı - Aşağı bakış açısı

if not os.path.exists(MODEL_PATH):
    print("Model indiriliyor...")
    url = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
    urllib.request.urlretrieve(url, MODEL_PATH)

base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    num_faces=1
)
detector = vision.FaceLandmarker.create_from_options(options)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
cap = cv2.VideoCapture(0)

center_x, center_y = None, None
print("Göz takibi başlatıldı! Merkeze bakıp 'C' tuşuna basarak kalibre et. Çıkış için 'Q'.")

try:
    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            time.sleep(0.01)
            continue

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        result = detector.detect(mp_image)

        if result.face_landmarks:
            landmarks = result.face_landmarks[0]
            # Sol iris merkezi (474)
            iris_x = landmarks[474].x
            iris_y = landmarks[474].y

            # İlk karede otomatik merkez al
            if center_x is None:
                center_x, center_y = iris_x, iris_y

            # Merkeze göre farkı hesapla ve dereceye çevir
            # Kamera ayna görüntüsü olduğu için sağ-sol yönünü -(iris_x - center_x) ile düzeltiyoruz
            yaw = -(iris_x - center_x) * YAW_SENSITIVITY
            pitch = -(iris_y - center_y) * PITCH_SENSITIVITY

            # opentrack UDP paketi: 6 adet double (X, Y, Z, Yaw, Pitch, Roll)
            packet = struct.pack("6d", 0.0, 0.0, 0.0, yaw, pitch, 0.0)
            sock.sendto(packet, (UDP_IP, UDP_PORT))

            # Ekranda küçük önizleme ve durum göster
            cv2.putText(frame, f"Yaw: {yaw:.1f} | Pitch: {pitch:.1f}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, "Merkezle: C | Cikis: Q", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        cv2.imshow("Goz Takip Kalibrasyon", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('c') or key == ord('C'):
            if result.face_landmarks:
                center_x = result.face_landmarks[0][474].x
                center_y = result.face_landmarks[0][474].y
                print("Merkez sıfırlandı!")
        elif key == ord('q') or key == ord('Q'):
            break

finally:
    cap.release()
    cv2.destroyAllWindows()
    sock.close()