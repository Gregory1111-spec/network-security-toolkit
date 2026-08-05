from datetime import datetime

log_file = "logs/scan_results.txt"
report_file = "reports/final_report.txt"

with open(log_file, "r") as log:
    data = log.read()

report = f"""
==============================
CYBERSECURITY SCAN REPORT
Generated: {datetime.now()}
==============================

SUMMARY:
- Network scan completed successfully
- Ports and services analyzed
- Suspicious activity flagged

DETAIL LOG:
------------------------------
{data}

RECOMMENDATIONS:
1. Close unused ports (21, 23, 3389)
2. Disable Telnet if active
3. Monitor SSH login attempts
4. Enable firewall rules
"""

with open(report_file, "w") as file:
    file.write(report)

print(f"[+] Report generated at {report_file}")
