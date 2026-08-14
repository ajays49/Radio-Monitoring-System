Radio Monitoring System
🎙️ Dead-air detection for Mixcloud Live streams. Get instant email alerts when your radio goes silent.
A lightweight Python monitor that watches your Mixcloud Live stream and sends email alerts if audio drops below a silence threshold for more than 90 seconds.
Built for Babylon Radio — running 24/7 on a remote Windows server via Task Scheduler.
________________________________________
What It Does
Feature	Description
Silence Detection	Samples the HLS audio stream every 15s using ffmpeg
90s Threshold	Triggers an alert only after 90 seconds of continuous silence
Email Alerts	Sends instant notifications to 2 addresses via Gmail SMTP
Auto-Recovery	Sends a “restored” email when audio comes back
24/7 Background	Runs silently via Windows Task Scheduler — no console window needed
________________________________________
How It Works
Mixcloud HLS Stream → ffmpeg volumedetect → Python analyzer → Gmail SMTP → Inbox
1.	Connects to your Mixcloud Live .m3u8 stream URL
2.	Uses ffmpeg to sample a 5-second audio chunk and measure mean volume (dB)
3.	If volume stays below -50 dB for 90 seconds → sends DEAD AIR alert
4.	When volume returns → sends AUDIO RESTORED confirmation
________________________________________
Requirements
•	Python 3.10+
•	ffmpeg (added to system PATH)
•	Gmail App Password (for SMTP authentication)
•	Mixcloud Live stream URL (.m3u8 from browser DevTools)
________________________________________
Quick Start
1. Install Dependencies
# Windows
py -m pip install requests

# Install ffmpeg via winget or from https://ffmpeg.org/download.html
winget install Gyan.FFmpeg
2. Configure
Open mixcloud_silence_monitor.py and fill in only one line:
EMAIL_APP_PASSWORD = "your_16_char_gmail_app_password"
Everything else is pre-configured: - Stream URL: https://live.mixcloud.com/hls/.../master.m3u8 - Sender: babylon.workspace@gmail.com - Recipients: info@babylonradio.com, ajaysriram.babylon@gmail.com
3. Run
# Interactive mode (for testing)
py mixcloud_silence_monitor.py

# Background mode (for 24/7)
pyw mixcloud_silence_monitor.py
4. Run as Windows Service (Recommended)
1.	Open Task Scheduler → Create Basic Task
2.	Name: Radio Monitoring System
3.	Trigger: When the computer starts
4.	Action: Start a program
5.	Program: pyw
6.	Arguments: Full path to mixcloud_silence_monitor.py
7.	Check “Run whether user is logged on or not”
8.	Click Run to start immediately
________________________________________
Configuration
Variable	Default	Description
STREAM_URL	(pre-filled)	Mixcloud HLS .m3u8 stream URL
EMAIL_APP_PASSWORD	(required)	Gmail 16-char App Password
SILENCE_THRESHOLD_DB	-50.0	dB level considered “silent”
SILENCE_TRIGGER_SECONDS	90	Seconds of silence before alerting
CHECK_INTERVAL_SECONDS	15	How often to sample the stream
SAMPLE_DURATION_SECONDS	5	Length of each audio sample
________________________________________
Tech Stack
•	Python 3.13 — core logic
•	ffmpeg — audio analysis (volume detect filter)
•	smtp lib — Gmail SMTP email delivery
•	Windows Task Scheduler — background daemon
________________________________________
License
MIT — free to use, modify, and share.
