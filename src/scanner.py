import nmap
from datetime import datetime

scanner = nmap.PortScanner()

target = input("Enter target IP/Subnet: ")

suspicious_ports = [21, 22, 23, 3389, 445]

log_file = "logs/scan_results.txt"

print("\n[+] Starting Security Scan...\n")

scanner.scan(hosts=target, arguments='-T4 -sS -sV')

with open(log_file, "a") as log:

    log.write("\n" + "="*60 + "\n")
    log.write(f"SCAN TIME: {datetime.now()}\n")
    log.write(f"TARGET: {target}\n")
    log.write("="*60 + "\n")

    for host in scanner.all_hosts():
        print(f"\nHost: {host}")
        print(f"State: {scanner[host].state()}")

        log.write(f"\nHost: {host}\n")
        log.write(f"State: {scanner[host].state()}\n")

        for proto in scanner[host].all_protocols():
            print(f"Protocol: {proto}")

            log.write(f"Protocol: {proto}\n")

            ports = scanner[host][proto].keys()

            for port in sorted(ports):
                state = scanner[host][proto][port]['state']
                service = scanner[host][proto][port].get('name', 'unknown')

                output = f"Port: {port} | State: {state} | Service: {service}"

                print(output)
                log.write(output + "\n")

                if port in suspicious_ports and state == "open":
                    alert = f"[ALERT] Suspicious Port Detected: {port} ({service})"
                    print(alert)
                    log.write(alert + "\n")

print(f"\n[+] Scan completed. Results saved to {log_file}")
