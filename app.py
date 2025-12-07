import os
import time
import threading
from datetime import datetime, time as dtime

import numpy as np
import schedule
from flask import Flask, render_template, jsonify
from sklearn.ensemble import IsolationForest

from telemetry_generator import (
    generate_telemetry_packet,
    pack_telemetry_to_binary,
    save_to_bin_file,
    read_all_telemetry_from_bin,
)

app = Flask(__name__)

TELEMETRY_FILE = "telemetry_log.bin"
PACKET_ID_COUNTER = 1

# Nightly test window (02:00–03:00 local time)
NIGHT_START = dtime(2, 0)   # 02:00
NIGHT_END = dtime(3, 0)     # 03:00

# Shared state for the dashboard
latest_packet = None

ai_status = "AI model not run yet."
ai_is_anomaly = False
ai_health_score = None
ai_anomalies = []
ai_recommendations = []
ai_param_status = {}

state_lock = threading.Lock()


# --------------------------------------------------------
#  Utility: check if we are inside the nightly window
# --------------------------------------------------------
def within_nightly_window() -> bool:
    """
    Returns True only when current local time is within NIGHT_START–NIGHT_END.
    Here the window is 02:00–03:00.
    """
    now = datetime.now().time()

    # Handles both normal and wrap-around windows
    if NIGHT_START <= NIGHT_END:
        return NIGHT_START <= now < NIGHT_END
    else:
        # e.g., 23:00–02:00 window
        return now >= NIGHT_START or now < NIGHT_END


# --------------------------------------------------------
#  Telemetry collection (scheduled job)
# --------------------------------------------------------
def run_telemetry_collection_and_logging():
    """
    Scheduled job:
    - Only runs inside nightly window.
    - Generates a telemetry packet.
    - Saves to binary file.
    - Updates latest_packet for the dashboard.
    """
    global PACKET_ID_COUNTER, latest_packet

    if not within_nightly_window():
        # Outside nightly window → do nothing
        return

    print("\n--- Scheduled Telemetry Collection ---")

    new_packet = generate_telemetry_packet(PACKET_ID_COUNTER)
    PACKET_ID_COUNTER += 1

    binary_data = pack_telemetry_to_binary(new_packet)
    save_to_bin_file(binary_data, TELEMETRY_FILE)

    with state_lock:
        latest_packet = new_packet

    print(
        f"Packet ID: {new_packet['packet_id']} | "
        f"CPU Temp: {new_packet['cpu_temp_C']} °C | "
        f"Battery: {new_packet['battery_V']} V | "
        f"RSSI: {new_packet['rssi_dBm']} dBm"
    )


# --------------------------------------------------------
#  Core AI analysis logic (NO time restriction)
#  - scheduled job will call this via a wrapper that checks time
#  - manual API can call it directly any time for demo
# --------------------------------------------------------
def run_ai_analysis_core():
    global ai_status, ai_is_anomaly, ai_health_score
    global ai_anomalies, ai_recommendations, ai_param_status

    print("\n\n--- AI Analysis Run ---")

    all_data = read_all_telemetry_from_bin(TELEMETRY_FILE)
    if not all_data:
        print("No data available for analysis.")
        return

    # Prepare features for AI anomaly detection
    features = [[p["cpu_temp_C"], p["battery_V"]] for p in all_data]
    X = np.array(features)

    model = IsolationForest(contamination=0.05, random_state=42)
    model.fit(X)

    latest = all_data[-1]
    latest_feature = np.array([[latest["cpu_temp_C"], latest["battery_V"]]])
    prediction = model.predict(latest_feature)  # -1 = anomaly, 1 = normal

    # --------------- Health model (start at 100, subtract if bad) ---------------
    health = 100
    anomalies = []
    recommendations = []
    param_status = {}

    # ---------------- BATTERY ----------------
    bv = latest["battery_V"]
    if bv < 7.0:
        param_status["Battery"] = "LOW"
        anomalies.append("Battery voltage below safe limit.")
        recommendations.append("Reduce payload load and recharge.")
        health -= 20
    elif bv > 8.4:
        param_status["Battery"] = "HIGH"
        anomalies.append("Battery voltage unusually high.")
        recommendations.append("Check power system regulator.")
        health -= 10
    else:
        param_status["Battery"] = "NORMAL"

    # ---------------- THERMAL ----------------
    temp = latest["cpu_temp_C"]
    if temp > 80:
        param_status["Thermal"] = "HOT"
        anomalies.append("CPU temperature above safe limit.")
        recommendations.append("Increase cooling or reduce CPU load.")
        health -= 25
    elif temp > 70:
        param_status["Thermal"] = "WARM"
        recommendations.append("Temperature trending high.")
        health -= 5
    else:
        param_status["Thermal"] = "NORMAL"

    # ---------------- COMMUNICATION (RSSI) ----------------
    rssi = latest["rssi_dBm"]

    if rssi > -80:
        # Strong signal
        param_status["Communication"] = "GOOD"

    elif rssi > -90:
        # Moderate / weak signal
        param_status["Communication"] = "WEAK"
        anomalies.append("Signal degradation detected.")
        recommendations.append("Monitor antenna pointing and link margin.")
        health -= 10

    else:
        # Very weak signal
        param_status["Communication"] = "CRITICAL"
        anomalies.append("Radio signal very weak.")
        recommendations.append("Check antenna alignment.")
        health -= 25

    # ---------------- ATTITUDE (AI / IsolationForest) ----------------
    if prediction[0] == -1:
        param_status["Attitude"] = "UNSTABLE"
        anomalies.append("Attitude deviation detected.")
        recommendations.append("Execute attitude correction maneuver.")
        health -= 25
        ai_status_text = "ANOMALY DETECTED"
        is_anomaly = True
    else:
        param_status["Attitude"] = "STABLE"
        ai_status_text = "Normal Operation"
        is_anomaly = False

    # Clamp health score between 0 and 100
    health = max(0, min(100, health))

    # Update shared state
    with state_lock:
        ai_status = ai_status_text
        ai_is_anomaly = is_anomaly
        ai_health_score = health
        ai_anomalies = anomalies
        ai_recommendations = recommendations
        ai_param_status = param_status

    print(
        f"Latest Packet ID: {latest['packet_id']} | "
        f"Health: {health}% | Status: {ai_status_text}"
    )


# --------------------------------------------------------
#  Wrapper for scheduled AI job (obeys nightly window)
# --------------------------------------------------------
def analyze_telemetry_with_ai():
    """
    Scheduled AI job:
    - Runs ONLY inside nightly window.
    - Calls the core AI analysis function.
    """
    if not within_nightly_window():
        return

    run_ai_analysis_core()


# --------------------------------------------------------
#  Background scheduler loop
# --------------------------------------------------------
def scheduler_loop():
    while True:
        schedule.run_pending()
        time.sleep(1)


def start_scheduler():
    # Demo cadence: every 5s / 20s
    schedule.every(5).seconds.do(run_telemetry_collection_and_logging)
    schedule.every(20).seconds.do(analyze_telemetry_with_ai)

    print("✅ Scheduler armed: telemetry every 5s, AI analysis every 20s (within 02:00–03:00).")

    t = threading.Thread(target=scheduler_loop, daemon=True)
    t.start()


# --------------------------------------------------------
#  Flask routes
# --------------------------------------------------------
@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/status")
def api_status():
    with state_lock:
        return jsonify(
            {
                "latest_packet": latest_packet,
                "ai_status": ai_status,
                "ai_is_anomaly": ai_is_anomaly,
                "health_score": ai_health_score,
                "anomalies": ai_anomalies,
                "recommendations": ai_recommendations,
                "parameter_status": ai_param_status,
            }
        )


@app.route("/api/run_ai_now", methods=["POST"])
def api_run_ai_now():
    """
    Manual trigger from the dashboard button.
    This ignores the nightly window on purpose,
    so you can demo AI analysis at any time.
    """
    run_ai_analysis_core()
    return jsonify({"ok": True})


# --------------------------------------------------------
#  Main entry point
# --------------------------------------------------------
if __name__ == "__main__":
    # Optional: clear old log at startup
    if os.path.exists(TELEMETRY_FILE):
        os.remove(TELEMETRY_FILE)
        print("🧹 Cleared old telemetry_log.bin")

    start_scheduler()
    app.run(debug=True)
