# Network Security Toolkit

A passive network monitoring & IDS-style analytics dashboard: Scapy for
capture, Streamlit for the UI, SQLite for storage, and rule-based
detection that **raises alerts but never blocks traffic**.

## ⚠️ Legal / Ethical Notice

Only run this against interfaces and networks you **own** or have
**explicit authorization** to monitor. Unauthorized packet capture can
violate wiretapping and computer-crime laws in most jurisdictions.

## Architecture

```
network-security-toolkit/
├── app.py            # Streamlit dashboard (entry point)
├── capture.py         # Background Scapy sniffing thread
├── analyzer.py         # Raw packet -> flat dict parsing
├── detector.py          # IDS-style detection rules -> alerts
├── alerts.py             # Email/Slack/Discord/Teams/webhook/syslog/desktop
├── packet_store.py        # Thread-safe in-memory shared state
├── database.py              # SQLite persistence (packets/alerts/devices/stats)
├── reports.py                # PDF/CSV/Excel report generation
├── config.py                  # YAML config loader
├── config.yaml                 # Default configuration
├── modules/
│   ├── traffic.py                # protocol dist., top talkers, timelines
│   ├── dns.py                      # DNS-specific views
│   ├── arp.py                       # ARP table + conflict detection
│   ├── bandwidth.py                   # bandwidth calculations
│   ├── geoip.py                         # optional GeoIP enrichment
│   ├── statistics.py                     # summaries, historical queries
│   └── exporters.py                       # CSV/pcap export helpers
├── data/       # SQLite DB + generated reports
├── captures/    # Rotated .pcap files
├── logs/         # Application logs
└── requirements.txt
```

## How the pieces fit together

1. **`capture.py`** runs `scapy.sniff()` in a background daemon thread. It
   is started/stopped from the Streamlit sidebar and is idempotent (won't
   spawn duplicate threads across Streamlit reruns).
2. Every packet is parsed by **`analyzer.py`** into a flat dict, then:
   - pushed into **`packet_store.py`**'s in-memory `PacketStore` (a ring
     buffer + running counters used for live dashboard metrics), and
   - batched into **`database.py`**'s SQLite tables for history/reporting,
     and
   - optionally appended to a rotating `.pcap` file.
3. **`detector.py`** runs a set of threshold/pattern-based rules against
   recent traffic (from `packet_store`) each time the Alerts tab renders,
   and persists new alerts to SQLite. Rules are de-duplicated per
   `(rule, source)` for 60s so a sustained condition doesn't spam alerts.
4. New alerts are handed to **`alerts.py`**, which fans them out to every
   enabled notification channel (email, Slack, Discord, Teams, generic
   webhook, syslog, desktop notification).
5. **`app.py`** ties it together into a multi-tab Streamlit dashboard:
   Overview (live metrics + charts), Live Packets (filterable table +
   pcap downloads), Alerts, DNS, ARP, Devices, and Reports.
6. **`reports.py`** produces PDF (ReportLab), CSV, and Excel reports with
   an executive summary, traffic overview, protocol breakdown, top hosts,
   alerts, and recommendations.

## Detection rules implemented

| Severity | Rule | Logic |
|---|---|---|
| Warning | New device detected | New MAC address observed |
| Warning | Unusual DNS query volume | queries/window from one host over threshold |
| Warning | Large outbound transfer | bytes/window from one host over threshold |
| Warning | Excessive ICMP traffic | ICMP packets/window from one host over threshold |
| High | High packet rate | pps from one host over threshold |
| High | Frequent ARP table changes | IP→MAC re-mappings/window over threshold |
| High | Many failed connection attempts | TCP RSTs/window over threshold |
| High | Unusual scanning behavior | unique dst ports/window from one host over threshold |
| Critical | Sustained traffic flood | pps from one host far above threshold |
| Critical | ARP spoofing indicator | one IP mapped to 2+ MACs within window |
| Critical | DNS tunneling indicator | high query count + long average query-name length |
| Critical | Multiple IDS rules triggered | 3+ distinct rules fired for the same host recently |

All thresholds live in `config.yaml` under `detection:`.

## Setup (local)

Requires Python 3.9+, and on Linux, `libpcap`; on Windows, install
[Npcap](https://npcap.com/) first.

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp config.yaml config.local.yaml   # edit thresholds, alert channels, etc.

# Raw sockets require elevated privileges:
sudo streamlit run app.py          # Linux/macOS
# On Windows, run your terminal as Administrator, then:
# streamlit run app.py
```

Open the dashboard at `http://localhost:8501`, then click **▶ Start** in
the sidebar to begin capturing.

## Setup (Docker)

```bash
docker compose up --build
```

`docker-compose.yml` uses `network_mode: host` and adds `NET_ADMIN`/
`NET_RAW` capabilities so Scapy can see host traffic — review this against
your own security posture before deploying to shared infrastructure.

## Configuring alerts

Edit `config.local.yaml` (copy from `config.yaml`) and set `enabled: true`
under whichever channels you want, e.g.:

```yaml
alerts:
  slack:
    enabled: true
    webhook_url: "https://hooks.slack.com/services/..."
```

Prefer environment variables for secrets:

```bash
export NST_SMTP_PASSWORD="..."
export NST_WEBHOOK_URL="https://..."
```

## Optional integrations

- **GeoIP** (`modules/geoip.py`): install `geoip2` and download a
  MaxMind GeoLite2-City database (free registration required); set
  `geoip.enabled: true` and `geoip.database_path` in config.
- **Desktop notifications** (`alerts.py`): install `plyer`.
- **Threat intel / WHOIS**: not included out of the box — these are
  external lookups you can wire into `modules/geoip.py` or a new
  `modules/threat_intel.py` following the same pattern (annotate only,
  never auto-block).

## Notes on the "AI summary" feature

`modules/statistics.py::plain_text_summary()` produces a deterministic
summary ("Between 14:00 and 15:00, X packets were captured from Y
hosts...") that mirrors the example in the architecture doc. Wiring this
into an actual LLM call (e.g., the Anthropic API) is straightforward: feed
`build_report_data()`'s output as context to a prompt and display the
response in the Reports tab — intentionally left out here since it
requires an API key and a decision about which model/provider to call.

## Security features included / left as follow-ups

Included: optional dashboard login gate (`dashboard.require_login`),
config-driven role field per user, `.gitignore`-friendly secrets via env
vars, audit-relevant data (alerts, devices) persisted in SQLite.

Left as follow-ups (noted here rather than half-implemented): HTTPS
termination (put this behind nginx/Caddy or `streamlit run --server.sslCertFile`),
real password hashing (swap the plaintext check in `app.py::check_login`
for `bcrypt`/`passlib`), and fine-grained RBAC beyond a single `role` field.

## Portfolio-quality enhancements

Added on top of the base toolkit:

- **Non-blocking auto-refresh** — `st_autorefresh` (from `streamlit-autorefresh`)
  replaces the old `time.sleep() + st.rerun()` pattern, so the UI stays
  responsive between refreshes instead of blocking the whole app thread.
- **Sidebar status indicators** — live 🟢/🔴 status for capture, database
  connectivity, alerting, and each configured notification channel, plus
  a running packets/sec readout.
- **Network map** (`modules/network_map.py`) — a force-directed host
  communication graph (NetworkX layout + Plotly rendering) on its own tab,
  with an adjustable lookback window.
- **IDS event timeline** — the Alerts tab now has a "Timeline View" showing
  recent detections as a scrolling, color-coded feed alongside the
  existing filterable list.
- **Global filters** — a single filter bar (protocol, IP, port, hostname,
  min. severity, lookback hours) stored in `st.session_state` and read by
  the Live Packets, Alerts, and Devices tabs consistently.
- **Global search** (`modules/search.py`) — one search box at the top of
  the page that matches against live packets, alert history, and the
  device inventory simultaneously.
- **Dark theme** — `.streamlit/config.toml` sets a dark, high-contrast
  base theme; `app.py` also injects a small CSS block for metric cards,
  the notification feed, and the footer.
- **Threat score** (`modules/threat_score.py`) — a transparent 0–100
  heuristic gauge on the Overview tab, combining recent alert severity,
  new-device count, traffic spikes, and DNS query volume. The full
  point breakdown is always shown next to the gauge — it's a triage
  signal, not a verdict.
- **Packet detail / hex dump** (`modules/packet_detail.py`) — enter a
  packet ID in the Live Packets tab to see a layer-by-layer field
  breakdown plus a hex dump. Raw bytes are kept for the most recent 500
  packets (`packet_store.py`'s `raw_bytes` ring buffer); older packets
  still show the reconstructed layer summary from the parsed row.
- **Notification center** — a rolling in-app feed (sidebar) of system
  events and alerts, independent of email/webhook delivery, backed by
  `PacketStore.notifications`.
- **Historical analytics** — a new tab charting traffic, bandwidth,
  alerts, active hosts, and device growth over the last hour/day/week/
  month, sourced from the `traffic_stats` table. `capture.py` now writes
  a snapshot roughly every 30 seconds while capturing.
- **Session recording** — name a session before hitting Start in the
  sidebar; it's tracked in a new `sessions` SQLite table (start/end time,
  packet count, alert count) and listed on the Sessions tab for later
  review.
- **Configuration page** — a form on the Configuration tab for capture
  interface/BPF filter, refresh interval, key detection thresholds, and
  alert-channel on/off toggles. Saves to `config.local.yaml` via
  `config.save_local_overrides()` and reloads `CONFIG` in place — no
  restart needed for most settings (capture changes need a restart of
  the capture thread; a few things like the DB path are intentionally
  read-only from the UI).
- **Dashboard footer** — a fixed status bar (version, capture state,
  packet count, DB backend, last-updated time).

None of this changes the toolkit's non-blocking philosophy: it still only
observes and alerts, never modifies or drops traffic.
