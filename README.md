# 📻 Radio Monitoring System

> **Automated off-air and dead-air monitoring system for live radio streams**

A lightweight Python-based monitoring system designed to continuously monitor a **Mixcloud live radio stream**, detect when the station goes **off-air**, identify **extended periods of silence (dead air)**, and automatically send **email alerts** when an issue occurs or when the stream recovers.

Built for reliable radio-stream monitoring with minimal infrastructure and simple deployment.

---

## 🚀 Features

* 📡 **Live Stream Monitoring**
  Continuously checks whether the configured Mixcloud radio channel is live.

* 🚨 **Off-Air Detection**
  Detects when no live stream is available and confirms the outage before sending an alert.

* 🔇 **Dead-Air Detection**
  Detects when the stream is live but audio remains below a configurable volume threshold.

* ⏱️ **Configurable Silence Detection**
  Sends an alert after a configurable period of continuous silence.

* 🔄 **Automatic Stream Recovery Detection**
  Automatically detects when the radio stream comes back online.

* 🔊 **Audio-Level Analysis**
  Uses FFmpeg's `volumedetect` filter to measure the average audio level of the stream.

* 📧 **Email Notifications**
  Sends automated alerts through Gmail SMTP.

* ✅ **Recovery Notifications**
  Sends confirmation emails when the stream or audio returns to normal.

* 🔁 **Automatic HLS URL Resolution**
  Extracts the live `.m3u8` stream URL directly from the Mixcloud live page.

* 💻 **Lightweight Architecture**
  Runs as a single Python process without requiring a database or external monitoring platform.

---

## 🏗️ System Architecture

```text
                    ┌──────────────────────┐
                    │   Mixcloud Live Page │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │  HLS Stream Resolver  │
                    │      (.m3u8 URL)      │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │    FFmpeg Monitor    │
                    │   Audio Sampling     │
                    └──────────┬───────────┘
                               │
                               ▼
                 ┌─────────────────────────────┐
                 │       Monitoring Logic      │
                 ├─────────────────────────────┤
                 │                             │
                 │  Stream Available?          │
                 │          │                  │
                 │     ┌────┴────┐             │
                 │     │         │             │
                 │    YES       NO             │
                 │     │         │             │
                 │     ▼         ▼             │
                 │  Measure    Off-Air         │
                 │   Audio      Check          │
                 │     │                       │
                 │     ▼                       │
                 │  Silence?                   │
                 │     │                       │
                 │   ┌─┴─┐                     │
                 │  YES  NO                    │
                 │   │   │                     │
                 │   ▼   ▼                     │
                 │ Dead  Normal                │
                 │ Air   Audio                 │
                 └───┬────┬────────────────────┘
                     │    │
                     ▼    ▼
              ┌──────────────────┐
              │  Gmail SMTP      │
              │ Email Alerts     │
              └──────────────────┘
```

---

## 🔍 How It Works

The monitoring process follows a continuous monitoring loop.

### 1. Resolve the Live Stream

The system loads the configured Mixcloud live page and searches for the active HLS stream URL.

```text
Mixcloud Live Page
        ↓
HTML Request
        ↓
Extract .m3u8 URL
        ↓
Live Stream URL
```

If no `.m3u8` stream is found, the channel is considered potentially **off-air**.

---

### 2. Confirm Off-Air Status

The system does not immediately trigger an off-air alert after a single failed check.

Instead, it uses:

```python
OFFAIR_CONFIRM_CHECKS = 2
```

This reduces false alerts caused by temporary network failures or stream resolution issues.

Once the configured number of consecutive checks fails, an off-air notification is sent.

---

### 3. Monitor Audio Levels

When a live stream is available, FFmpeg samples the stream for a configurable duration.

```python
SAMPLE_DURATION_SECONDS = 5
```

The `volumedetect` audio filter is used to calculate the stream's mean volume.

Example:

```text
Volume: -18.4 dB
```

---

### 4. Detect Dead Air

The system compares the measured audio level against the configured silence threshold.

```python
SILENCE_THRESHOLD_DB = -50.0
```

If the audio remains below this threshold continuously, a silence timer starts.

```text
Audio below threshold
        ↓
Start silence timer
        ↓
Continue monitoring
        ↓
90+ seconds?
        ↓
Send dead-air alert
```

The default configuration triggers an alert after:

```python
SILENCE_TRIGGER_SECONDS = 90
```

---

### 5. Detect Recovery

The system also monitors recovery conditions.

If the radio was previously:

* OFF AIR
* Experiencing DEAD AIR

and the stream/audio becomes available again, a recovery email is automatically sent.

This means the monitoring system provides both:

```text
🚨 Problem detected
        ↓
📧 Alert sent

        ...

✅ Problem resolved
        ↓
📧 Recovery notification sent
```

---

# 🛠️ Technology Stack

| Technology            | Purpose                              |
| --------------------- | ------------------------------------ |
| **Python 3**          | Core monitoring application          |
| **FFmpeg**            | Stream processing and audio analysis |
| **Mixcloud HLS**      | Live radio stream source             |
| **Python urllib**     | Fetching Mixcloud live pages         |
| **SMTP / Gmail**      | Email notifications                  |
| **Regex**             | HLS stream URL extraction            |
| **Python subprocess** | FFmpeg process execution             |
| **Python logging**    | Runtime monitoring and diagnostics   |

---

# 📂 Project Structure

```text
Radio-Monitoring-System/
│
├── babylon_monitor.py
├── README.md
└── .gitignore
```

---

# ⚙️ Configuration

The monitoring system can be configured directly inside `babylon_monitor.py`.

### Mixcloud Stream

```python
MIXCLOUD_URL = "https://www.mixcloud.com/live/BabylonRadio/"
```

You can replace this with your own Mixcloud live page.

---

### Email Recipients

```python
EMAIL_FROM = "your-monitoring-email@gmail.com"

EMAIL_TO = [
    "recipient@example.com",
    "another-recipient@example.com",
]
```

The system supports multiple recipients.

---

### Gmail App Password

The application uses a Gmail App Password for SMTP authentication.

```python
EMAIL_APP_PASSWORD = "YOUR_16_CHARACTER_APP_PASSWORD"
```

**Never commit your real App Password to GitHub.**

Use an environment variable or another secure secret-management approach for production deployments.

---

# 🔐 Recommended Environment Variables

For a production deployment, credentials should not be hardcoded into the source code.

Instead of:

```python
EMAIL_APP_PASSWORD = "your-password"
```

use an environment variable:

```python
import os

EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD")
```

Then configure:

```text
EMAIL_APP_PASSWORD=your_app_password
```

This prevents sensitive credentials from being exposed in the Git repository.

---

# 📊 Monitoring Parameters

The system provides several configurable monitoring parameters.

| Parameter                 |    Default | Description                                             |
| ------------------------- | ---------: | ------------------------------------------------------- |
| `SILENCE_THRESHOLD_DB`    | `-50.0 dB` | Audio level below which the stream is considered silent |
| `SILENCE_TRIGGER_SECONDS` |   `90 sec` | Continuous silence required before an alert             |
| `CHECK_INTERVAL_SECONDS`  |   `15 sec` | Time between monitoring cycles                          |
| `SAMPLE_DURATION_SECONDS` |    `5 sec` | Duration of each FFmpeg audio sample                    |
| `OFFAIR_CONFIRM_CHECKS`   |        `2` | Failed checks required to confirm off-air status        |

---

# 💻 Installation

## 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/Radio-Monitoring-System.git
```

Navigate into the project:

```bash
cd Radio-Monitoring-System
```

---

## 2. Install Python

Make sure Python 3 is installed.

Check your installation:

```bash
python --version
```

or on Windows:

```bash
py --version
```

---

## 3. Install FFmpeg

FFmpeg is required for audio stream analysis.

Verify that FFmpeg is installed:

```bash
ffmpeg -version
```

If the command is not recognized, install FFmpeg and make sure it is added to your system `PATH`.

---

## 4. Configure the Monitor

Open:

```text
babylon_monitor.py
```

Update:

```python
MIXCLOUD_URL
EMAIL_FROM
EMAIL_TO
EMAIL_APP_PASSWORD
```

and adjust the monitoring thresholds if required.

---

## 5. Run the Monitor

### Windows

```bash
py babylon_monitor.py
```

### Linux / macOS

```bash
python3 babylon_monitor.py
```

The application will remain running and continuously monitor the stream.

---

# 🖥️ Example Runtime Output

When the stream is operating normally:

```text
2026-08-17 14:00:00 [INFO] BabylonRadio Off-Air & Silence Monitor started
2026-08-17 14:00:00 [INFO] Watching: https://www.mixcloud.com/live/BabylonRadio/
2026-08-17 14:00:00 [INFO] Dead-air alert after 90s of silence
2026-08-17 14:00:02 [INFO] Live stream found.
2026-08-17 14:00:08 [INFO] Volume: -18.4 dB
2026-08-17 14:00:23 [INFO] Volume: -20.1 dB
2026-08-17 14:00:38 [INFO] Volume: -17.9 dB
```

---

# 🚨 Example Dead-Air Detection

If the stream remains silent:

```text
[INFO] Volume: -55.2 dB
[WARNING] Silence detected — starting timer...

[WARNING] Silent for 15s...
[WARNING] Silent for 30s...
[WARNING] Silent for 45s...
[WARNING] Silent for 60s...
[WARNING] Silent for 75s...
[WARNING] Silent for 90s...

[WARNING] DEAD AIR ALERT
[INFO] Alert email sent
```

The configured recipients receive an email notification.

---

# 📡 Example Off-Air Detection

If the Mixcloud live stream cannot be found:

```text
[INFO] Channel not live — will retry.
[INFO] Channel not live — will retry.
[WARNING] OFF AIR confirmed
[INFO] Alert email sent
```

The system sends an off-air notification after the configured confirmation checks.

---

# 🔄 Recovery Monitoring

Recovery is automatically detected.

### Stream recovery

```text
🚨 BabylonRadio is OFF AIR
        ↓
Stream becomes available
        ↓
✅ BabylonRadio is back ON AIR
```

### Audio recovery

```text
🚨 BabylonRadio DEAD AIR
        ↓
Audio returns
        ↓
✅ Sound is back
```

This allows the system to monitor the complete incident lifecycle rather than only detecting failures.

---

# 📧 Email Alerts

The monitoring system can send notifications for the following events:

| Event              | Notification                  |
| ------------------ | ----------------------------- |
| Monitor started    | ✅ Startup email               |
| Stream unavailable | 🚨 Off-air alert              |
| Stream restored    | ✅ Back-on-air notification    |
| Extended silence   | 🚨 Dead-air alert             |
| Audio restored     | ✅ Sound-restored notification |

---

# 🧠 Monitoring Logic

The core state-management logic can be represented as:

```text
                    START
                      │
                      ▼
              Resolve HLS Stream
                      │
              ┌───────┴────────┐
              │                │
           FOUND            NOT FOUND
              │                │
              ▼                ▼
        Sample Audio       Off-Air Counter
              │                │
              ▼                ▼
       Stream Reachable?    Confirm Failure
              │                │
        ┌─────┴─────┐          ▼
        │           │      OFF-AIR ALERT
       YES          NO
        │           │
        ▼           ▼
   Analyze Audio   Re-resolve
        │
        ▼
  Below Threshold?
        │
   ┌────┴────┐
   │         │
  YES        NO
   │         │
   ▼         ▼
Start/Track  Reset
Silence      Silence Timer
   │
   ▼
90+ Seconds?
   │
   ▼
DEAD-AIR ALERT
   │
   ▼
Continue Monitoring
   │
   ▼
Audio Restored
   │
   ▼
RECOVERY ALERT
```

---

# 🛡️ False Positive Protection

The monitor includes several mechanisms to reduce unnecessary alerts:

### Off-Air Confirmation

The system requires multiple failed checks before declaring the station off-air.

```python
OFFAIR_CONFIRM_CHECKS = 2
```

### Continuous Silence Requirement

A short audio interruption does not immediately trigger a dead-air alert.

The silence must remain below the configured threshold for:

```python
90 seconds
```

by default.

### Automatic Reset

When audio returns above the silence threshold, the silence timer is reset.

---

# ⚠️ Important Security Note

**Do not upload Gmail credentials or App Passwords to GitHub.**

The original development configuration may contain sensitive credentials. Before pushing this project to GitHub:

1. Remove the real Gmail App Password.
2. Replace it with an environment variable.
3. Add `.env` to `.gitignore`.
4. If a password has already been exposed, revoke it immediately and generate a new App Password.

Example `.gitignore`:

```gitignore
# Environment variables
.env
.env.*

# Python
__pycache__/
*.py[cod]
*.pyo

# Virtual environments
venv/
.venv/
env/

# IDE
.vscode/
.idea/

# OS
.DS_Store
Thumbs.db
```

---

# 🔧 Potential Improvements

Future versions of the monitoring system could include:

* [ ] Web-based monitoring dashboard
* [ ] Real-time stream status visualization
* [ ] Persistent incident history
* [ ] Database-backed monitoring logs
* [ ] Discord / Slack / Microsoft Teams notifications
* [ ] SMS or phone-call alerts
* [ ] Multiple radio station monitoring
* [ ] Multiple stream source support
* [ ] Automatic restart/recovery actions
* [ ] System health monitoring
* [ ] Docker deployment
* [ ] Cloud deployment
* [ ] Prometheus/Grafana integration
* [ ] Configurable alert escalation
* [ ] Historical audio-level graphs
* [ ] Monitoring uptime statistics

---

# 📈 Possible Production Architecture

A more scalable version could use:

```text
                   Radio Stream
                        │
                        ▼
                Stream Monitor
                        │
              ┌─────────┴─────────┐
              │                   │
          Audio Data          Stream State
              │                   │
              ▼                   ▼
        Audio Analyzer       Status Manager
              │                   │
              └─────────┬─────────┘
                        │
                        ▼
                 Alert Manager
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
      Email           Slack           SMS
        │               │               │
        └───────────────┼───────────────┘
                        ▼
                  Monitoring DB
                        │
                        ▼
                 Web Dashboard
```

This would allow the system to evolve from a local monitoring script into a complete **radio station reliability monitoring platform**.

---

# 🎯 Use Cases

This project can be used for:

* Internet radio stations
* Online broadcasting platforms
* Live audio streams
* Podcast livestreams
* Community radio stations
* 24/7 internet radio
* Streaming infrastructure monitoring
* Audio pipeline monitoring
* Broadcast reliability monitoring

---

# 📝 Current Scope

The current implementation focuses specifically on:

```text
Mixcloud Live
      ↓
HLS Stream
      ↓
FFmpeg Audio Analysis
      ↓
Off-Air / Dead-Air Detection
      ↓
Email Notification
```

The project intentionally keeps the architecture lightweight and dependency-free outside of Python and FFmpeg.

---

# 🤝 Contributing

Contributions, suggestions, and improvements are welcome.

To contribute:

```bash
git clone https://github.com/YOUR_USERNAME/Radio-Monitoring-System.git

cd Radio-Monitoring-System

git checkout -b feature/your-feature

# Make your changes

git add .

git commit -m "Add your feature"

git push origin feature/your-feature
```

Then open a Pull Request.

---

# 📜 License

This project is available under the **MIT License**.

See the `LICENSE` file for more information.

---

# 👨‍💻 Author

**Ajay Sriram**

Computer Science | Artificial Intelligence | Machine Learning | Software Development

This project was developed as a practical monitoring solution for detecting live radio-stream availability and audio failures.

---

## ⭐ Project Summary

**Radio Monitoring System** is a Python-based automated monitoring solution that continuously checks a live Mixcloud radio stream, analyzes its audio using FFmpeg, detects **off-air conditions and prolonged dead air**, and automatically sends **incident and recovery notifications via email**.

```text
📡 Monitor
   ↓
🔍 Detect
   ↓
🚨 Alert
   ↓
🔄 Recover
   ↓
✅ Notify
```

If you find this project useful, consider giving the repository a ⭐ on GitHub.
