import re

suspicious_ports = [21, 22, 23, 3389]

with open("logs/traffic_logs.txt", "r") as file:
    data = file.read()

for port in suspicious_ports:
    if str(port) in data:
        print(f"[ALERT] Suspicious Port Activity Detected: {port}")
