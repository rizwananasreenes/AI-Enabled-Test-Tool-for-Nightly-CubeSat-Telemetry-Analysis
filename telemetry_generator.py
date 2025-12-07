# telemetry_generator.py

import time
import random
import struct

# --- CUBESAT TELEMETRY DEFINITION ---
# This dictionary represents the health status of a CubeSat
def generate_telemetry_packet(packet_id):
    """Generates a sample telemetry packet."""
    
    # Simulate health parameters
    cpu_temp = round(random.uniform(25.0, 55.0), 2)  # Degrees Celsius
    battery_voltage = round(random.uniform(7.0, 8.4), 2) # Volts (e.g., a 2-cell Li-ion)
    rssi = random.randint(-110, -70) # Radio Signal Strength Indicator (dBm)
    uptime = random.randint(3600, 86400) # Seconds since last boot
    
    # State indicator (0: OK, 1: Minor Warning, 2: Critical)
    # The AI/ML feature will likely analyze these states later
    status_code = 0
    if cpu_temp > 50.0:
        status_code = 1 # Warning: High CPU Temp
    if battery_voltage < 7.2:
        status_code = 2 # Critical: Low Battery

    telemetry_packet = {
        "packet_id": packet_id,
        "timestamp": int(time.time()), # Unix timestamp
        "cpu_temp_C": cpu_temp,
        "battery_V": battery_voltage,
        "rssi_dBm": rssi,
        "uptime_sec": uptime,
        "status_code": status_code,
    }
    
    return telemetry_packet

TELEMETRY_FORMAT = ">IIffhII"

def pack_telemetry_to_binary(packet):
    """Converts the telemetry dictionary into a raw binary byte string."""
    
    # The values must be in the exact order specified by the format string (TELEMETRY_FORMAT)
    # The order is: packet_id, timestamp, cpu_temp_C, battery_V, rssi_dBm, uptime_sec, status_code
    packed_data = struct.pack(
        TELEMETRY_FORMAT,
        packet["packet_id"],
        packet["timestamp"],
        packet["cpu_temp_C"],
        packet["battery_V"],
        packet["rssi_dBm"],
        packet["uptime_sec"],
        packet["status_code"]
    )
    
    return packed_data

# telemetry_generator.py

# ... (Existing code for imports, definitions, pack_telemetry_to_binary, etc.)

TELEMETRY_PACKET_SIZE = struct.calcsize(TELEMETRY_FORMAT) # Calculates the size (30 bytes)

def unpack_binary_to_telemetry(binary_data):
    """Converts a raw binary byte string back into a telemetry dictionary."""
    
    # Check if the data size is correct
    if len(binary_data) != TELEMETRY_PACKET_SIZE:
        raise ValueError(f"Data size mismatch. Expected {TELEMETRY_PACKET_SIZE} bytes, got {len(binary_data)}.")
    
    # Unpack the binary data tuple using the format string
    unpacked_data = struct.unpack(TELEMETRY_FORMAT, binary_data)
    
    # Convert the tuple back into a readable dictionary
    telemetry_packet = {
        "packet_id": unpacked_data[0],
        "timestamp": unpacked_data[1],
        "cpu_temp_C": unpacked_data[2],
        "battery_V": unpacked_data[3],
        "rssi_dBm": unpacked_data[4],
        "uptime_sec": unpacked_data[5],
        "status_code": unpacked_data[6],
    }
    
    return telemetry_packet

def read_all_telemetry_from_bin(filename="telemetry_log.bin"):
    """Reads all raw packets from the binary file and returns them as a list of dictionaries."""
    all_packets = []
    
    try:
        with open(filename, 'rb') as f: # 'rb' is Read Binary mode
            while True:
                # Read exactly one packet's worth of bytes
                raw_packet = f.read(TELEMETRY_PACKET_SIZE)
                
                # Stop if we hit the end of the file
                if not raw_packet:
                    break
                    
                # Unpack and append the data
                packet_dict = unpack_binary_to_telemetry(raw_packet)
                all_packets.append(packet_dict)
                
    except FileNotFoundError:
        print(f"File not found: {filename}")
        
    return all_packets

# telemetry_generator.py

# ... (existing functions)

def save_to_bin_file(binary_data, filename="telemetry_log.bin"):
    """Appends raw binary data to a specified file."""
    # 'ab' stands for Append Binary mode
    try:
        with open(filename, 'ab') as f:
            f.write(binary_data)
        print(f"✅ Successfully appended {len(binary_data)} bytes to {filename}")
    except IOError as e:
        print(f"❌ Error writing to file: {e}")


if __name__ == "__main__":
    # 1. Generate the packet
    sample_packet = generate_telemetry_packet(1)
    
    print("--- Sample Telemetry Packet ---")
    print(sample_packet)
    print("-------------------------------")
    
    # 2. Convert to binary
    binary_packet = pack_telemetry_to_binary(sample_packet)
    print(f"Binary Data: {binary_packet}")
    
    # 3. Save to .bin file
    save_to_bin_file(binary_packet)
