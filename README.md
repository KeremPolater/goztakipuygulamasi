# Eye & Head Tracking App (Webcam Tracker)

A lightweight desktop head- and eye-tracking controller that uses a standard webcam and streams tracking data over UDP to **OpenTrack** for supported PC games.

---

## Installation

Follow these steps in order for a clean setup:

1. **Install Required Runtime:**
   - Make sure **Microsoft Visual C++ Redistributable (x64)** is installed on your system. If not, download and install it from the [Official Microsoft Download Page](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
2. **Install OpenTrack:**
   - Download and run the **OpenTrack** installer (`opentrack-2026.1.0-win32-setup.exe`) from the **Releases** section on the right *(skip this step if OpenTrack is already installed on your PC)*.
3. **Download the Application:**
   - Download the latest `GozTakip` `.exe` package from the **Releases** tab and extract it to a folder on your PC.

---

## Usage

No extra configuration is required—just launch the programs in this order:

1. **Open the Main App:** Launch `GozTakip` (or `launcher_gui.exe`) and make sure your webcam is detected.
2. **Start the Sender:** Enable/start the **Sender** (`gonderici`) module from the interface.
3. **Open OpenTrack:** Launch OpenTrack (it will automatically receive tracking data via UDP).
4. **Launch Your Game:** Start any OpenTrack-supported game without changing any additional settings—your head and eye movements will map directly to the in-game camera.
