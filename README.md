# AI-Enabled Nightly Telemetry Analysis Tool for CubeSat Systems

This project implements a complete **AI-enabled test tool** designed to automate nightly health assessment of CubeSat telemetry data.  
It fulfills the internship problem statement requirement to generate telemetry, store it in binary format, process it on a schedule, apply AI algorithms, and provide a human-interactive GUI.

---

## 🚀 Features

### ✔ 1. Telemetry Generation  
Simulates real CubeSat subsystem parameters:
- CPU Temperature (°C)
- Battery Voltage (V)
- RSSI (Signal Strength, dBm)
- Uptime (seconds)
- Timestamp
- Status Code
- Packet ID

### ✔ 2. Binary Telemetry Logging  
- Telemetry is encoded using `struct.pack()`  
- Stored sequentially in `telemetry_log.bin`  
- Efficient, compact, and similar to real onboard spacecraft logging  

### ✔ 3. Scheduled Nightly Processing (02:00–03:00 AM)  
Inside the nightly window:
- Telemetry generated every **5 seconds**
- AI analysis executed every **20 seconds**

Outside the window:
- System remains idle  
- Manual AI analysis is still available from the dashboard  

### ✔ 4. AI-Based Anomaly Detection  
Using **IsolationForest**, the system:
- Learns normal operating behavior  
- Detects anomalies in temperature, battery, RSSI, and attitude  
- Computes a **Health Score (0–100)**  
- Assigns subsystem status (GOOD / NORMAL / WEAK / CRITICAL)  
- Provides corrective recommendations  

### ✔ 5. Interactive Web Dashboard  
Built with **Flask + HTML/CSS/JS**, featuring:
- Real-time telemetry snapshot  
- Health bar visualization  
- Detected anomalies  
- Recommendations panel  
- Manual “Run AI Analysis” button (works anytime)

---

## 📂 Project Structure

.
├── app.py # Main Flask app, scheduler, AI logic
├── telemetry_generator.py # Telemetry generator + binary pack/unpack
├── telemetry_log.bin # Auto-generated binary log (optional)
└── templates/
└── dashboard.html # Interactive dashboard UI

---

## 🧠 How the System Works

### 📌 Nightly Automation  
Between **02:00–03:00 AM**, the system automatically:
1. Generates telemetry every 5 seconds  
2. Performs AI-based anomaly detection every 20 seconds  
3. Logs all data to binary  
4. Updates dashboard health status  

### 📌 Manual Override  
The dashboard includes **Run AI Analysis** which:
- Works anytime (24/7)
- Immediately analyzes all telemetry in the `.bin` file  
- Is useful for demos or debugging  

### 💡 Future Improvements

Add trend graphs (temperature, battery over time)
PDF report generation after nightly test
Email/SMS alerts for critical anomalies
Multi-satellite monitoring dashboard
Use real CubeSat telemetry streams
---
Copy code
http://127.0.0.1:5000
Dashboard auto-refreshes every 2 seconds.
