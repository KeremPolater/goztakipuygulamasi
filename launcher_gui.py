import multiprocessing
import os
import sys
import subprocess
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.widgets.scrolled import ScrolledText
from tkinter import messagebox

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

def run_tracker_process(yaw_sens, pitch_sens, cam_index):
    import socket
    import struct
    import time
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision

    UDP_IP = "127.0.0.1"
    UDP_PORT = 4242
    model_path = resource_path("face_landmarker.task")

    base_options = python.BaseOptions(model_asset_path=model_path)
    options = vision.FaceLandmarkerOptions(base_options=base_options, num_faces=1)
    detector = vision.FaceLandmarker.create_from_options(options)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    cap = cv2.VideoCapture(cam_index)
    center_x, center_y = None, None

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
                iris_x = landmarks[474].x
                iris_y = landmarks[474].y

                if center_x is None:
                    center_x, center_y = iris_x, iris_y

                yaw = -(iris_x - center_x) * yaw_sens
                pitch = -(iris_y - center_y) * pitch_sens

                packet = struct.pack("6d", 0.0, 0.0, 0.0, yaw, pitch, 0.0)
                sock.sendto(packet, (UDP_IP, UDP_PORT))

                cv2.putText(frame, f"Yaw: {yaw:.1f} | Pitch: {pitch:.1f}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(frame, "Merkezle: C | Cikis: Q", (10, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

            cv2.imshow("Goz Takip Kalibrasyon", frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord('c'), ord('C')) and result.face_landmarks:
                center_x = result.face_landmarks[0][474].x
                center_y = result.face_landmarks[0][474].y
            elif key in (ord('q'), ord('Q')):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        sock.close()

class GozTakipLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("Göz Takip Başlatıcı")
        self.root.geometry("460x420")
        self.tracker_proc = None

        tb.Label(root, text="Göz & Kafa Takip Kontrol Paneli", font=("Segoe UI", 14, "bold")).pack(pady=15)

        frame_sens = tb.Labelframe(root, text="Ayarlar", padding=10)
        frame_sens.pack(fill=X, padx=20, pady=5)

        tb.Label(frame_sens, text="Yatay Hassasiyet (Sağ-Sol):").grid(row=0, column=0, sticky=W, pady=5)
        self.yaw_var = tb.DoubleVar(value=140.0)
        tb.Entry(frame_sens, textvariable=self.yaw_var, width=10).grid(row=0, column=1, padx=10)

        tb.Label(frame_sens, text="Dikey Hassasiyet (Yukarı-Aşağı):").grid(row=1, column=0, sticky=W, pady=5)
        self.pitch_var = tb.DoubleVar(value=90.0)
        tb.Entry(frame_sens, textvariable=self.pitch_var, width=10).grid(row=1, column=1, padx=10)

        tb.Label(frame_sens, text="Kamera Seçimi (Varsayılan: 0):").grid(row=2, column=0, sticky=W, pady=5)
        self.cam_var = tb.IntVar(value=0)
        tb.Combobox(frame_sens, textvariable=self.cam_var, values=[0, 1, 2, 3], width=8, state="readonly").grid(row=2, column=1, padx=10)

        btn_frame = tb.Frame(root)
        btn_frame.pack(pady=15)

        self.btn_start = tb.Button(btn_frame, text="Takibi Başlat", bootstyle=SUCCESS, width=18, command=self.start_tracking)
        self.btn_start.grid(row=0, column=0, padx=5)

        self.btn_stop = tb.Button(btn_frame, text="Durdur", bootstyle=DANGER, width=18, command=self.stop_tracking, state=DISABLED)
        self.btn_stop.grid(row=0, column=1, padx=5)

        tb.Button(root, text="opentrack'i Aç", bootstyle=INFO, width=38, command=self.launch_opentrack).pack(pady=5)

        self.log_box = ScrolledText(root, height=5, autohide=True)
        self.log_box.pack(fill=BOTH, expand=True, padx=20, pady=10)
        self.log("Hazır. 1) opentrack'i açıp Start'a basın. 2) Takibi Başlat'a tıklayın.")

    def log(self, text):
        self.log_box.insert(END, text + "\n")
        self.log_box.see(END)

    def start_tracking(self):
        if self.tracker_proc and self.tracker_proc.is_alive():
            return
        self.tracker_proc = multiprocessing.Process(
            target=run_tracker_process,
            args=(self.yaw_var.get(), self.pitch_var.get(), self.cam_var.get()),
            daemon=True
        )
        self.tracker_proc.start()
        self.btn_start.config(state=DISABLED)
        self.btn_stop.config(state=NORMAL)
        self.log(f"Kamera {self.cam_var.get()} ve göz takibi başlatıldı (UDP: 4242).")

    def stop_tracking(self):
        if self.tracker_proc and self.tracker_proc.is_alive():
            self.tracker_proc.terminate()
            self.tracker_proc.join()
        self.btn_start.config(state=NORMAL)
        self.btn_stop.config(state=DISABLED)
        self.log("Göz takibi durduruldu.")

    def launch_opentrack(self):
        possible_paths = [
            r"C:\Program Files (x86)\opentrack\opentrack.exe",
            r"C:\Program Files\opentrack\opentrack.exe"
        ]
        for path in possible_paths:
            if os.path.exists(path):
                subprocess.Popen([path])
                self.log("opentrack başlatıldı.")
                return
        messagebox.showwarning("Bulunamadı", "opentrack.exe otomatik bulunamadı, lütfen Başlat menüsünden açın.")

if __name__ == "__main__":
    multiprocessing.freeze_support()
    app = tb.Window(themename="darkly")
    GozTakipLauncher(app)
    app.mainloop()