#!/usr/bin/env python3
"""
BabylonRadio Silence Monitor
============================
Monitors the Mixcloud Live HLS stream for dead air (>90s silence)
and sends email alerts to 2 recipients.

Requires: ffmpeg installed and available in PATH

SETUP:
1. Install ffmpeg: https://ffmpeg.org/download.html (add to PATH)
2. Fill in your Gmail App Password below (the ONLY thing you need to change)
3. Save this file as: mixcloud_silence_monitor.py
4. Run: py mixcloud_silence_monitor.py
"""

import subprocess
import re
import time
import smtplib
import ssl
import logging
import sys
from datetime import datetime
from email.mime.text import MIMEText

# ==================== CONFIGURATION ====================
# Stream URL (already filled in for you)
STREAM_URL = "Fit the m3u8 url of your Mixcloud Live stream here, e.g. https://stream.mixcloud.com/stream/your_stream_id.m3u8"

# Email settings (already filled in for you)
EMAIL_FROM = "the mail address you want to send from, e.g. your Gmail address"
EMAIL_TO = [
    "the first recipient's email address",
    "the second recipient's email address",
]
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

# ONLY THING YOU NEED TO CHANGE: Paste your 16-char Gmail App Password here
# (Remove spaces if Google gave you any)
EMAIL_APP_PASSWORD = "PASTE_YOUR_16_CHAR_APP_PASSWORD_HERE"

# Tuning
SILENCE_THRESHOLD_DB = -50.0   # dB: audio below this is "silent"
SILENCE_TRIGGER_SECONDS = 90   # Alert after 90 seconds of silence
CHECK_INTERVAL_SECONDS = 15    # Sample audio every 15 seconds
SAMPLE_DURATION_SECONDS = 5    # Analyze 5-second audio chunks
# ========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)


def get_mean_volume(stream_url: str) -> float:
    """Use ffmpeg volumedetect to get mean volume of a short sample."""
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "info",
        "-i", stream_url,
        "-t", str(SAMPLE_DURATION_SECONDS),
        "-af", "volumedetect",
        "-f", "null",
        "-"
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=SAMPLE_DURATION_SECONDS + 15
        )
        output = result.stdout

        match = re.search(r"mean_volume:\s+(-?\d+\.\d+)\s+dB", output)
        if match:
            return float(match.group(1))
        else:
            logging.warning("Could not parse volume from ffmpeg output")
            return -100.0

    except subprocess.TimeoutExpired:
        logging.error("ffmpeg timed out — stream may be down")
        return -100.0
    except FileNotFoundError:
        logging.error("ffmpeg not found! Please install ffmpeg and add it to your system PATH.")
        logging.error("Download: https://ffmpeg.org/download.html")
        sys.exit(1)
    except Exception as e:
        logging.error(f"ffmpeg error: {e}")
        return -100.0


def send_alert(subject: str, body: str):
    """Send email to both recipients."""
    try:
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = EMAIL_FROM
        msg["To"] = ", ".join(EMAIL_TO)

        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls(context=context)
            server.login(EMAIL_FROM, EMAIL_APP_PASSWORD)
            server.sendmail(EMAIL_FROM, EMAIL_TO, msg.as_string())

        logging.info(f"Alert email sent to {len(EMAIL_TO)} recipients")
    except smtplib.SMTPAuthenticationError:
        logging.error("Email failed: Authentication error. Check your App Password.")
    except Exception as e:
        logging.error(f"Failed to send email: {e}")


def main():
    # Validate config
    if EMAIL_APP_PASSWORD == "PASTE_YOUR_16_CHAR_APP_PASSWORD_HERE":
        print("\n" + "=" * 60)
        print("SETUP ERROR: You need to paste your Gmail App Password.")
        print("=" * 60 + "\n")
        sys.exit(1)

    silence_start = None
    alert_sent = False

    logging.info("=" * 60)
    logging.info("BabylonRadio Silence Monitor Started")
    logging.info(f"Stream: {STREAM_URL}")
    logging.info(f"Silence threshold: {SILENCE_THRESHOLD_DB} dB")
    logging.info(f"Alert after: {SILENCE_TRIGGER_SECONDS}s of silence")
    logging.info(f"Alerts go to: {', '.join(EMAIL_TO)}")
    logging.info("=" * 60)

    while True:
        volume = get_mean_volume(STREAM_URL)
        now = datetime.now()

        logging.info(f"Sampled volume: {volume:.1f} dB")

        if volume <= SILENCE_THRESHOLD_DB:
            if silence_start is None:
                silence_start = now
                logging.warning("Silence detected — starting timer...")
            else:
                elapsed = (now - silence_start).total_seconds()
                logging.warning(f"Silent for {int(elapsed)}s...")

                if elapsed >= SILENCE_TRIGGER_SECONDS and not alert_sent:
                    send_alert(
                        subject="🚨 BabylonRadio DEAD AIR Alert",
                        body=(
                            f"Your Mixcloud Live stream has been silent for "
                            f"{int(elapsed)} seconds.\n\n"
                            f"Stream: "your stream link" \n"
                            f"Detected at: {now.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                            f"Please check PlayItLive / OBS immediately."
                        )
                    )
                    alert_sent = True
        else:
            if silence_start is not None:
                elapsed = (now - silence_start).total_seconds()
                logging.info(f"Audio restored after {int(elapsed)}s of silence")
                if alert_sent:
                    send_alert(
                        subject="✅ Your Mixcloud Live Stream is Back Online",
                        body=(
                            f"Audio is back. Stream was silent for {int(elapsed)} seconds.\n"
                            f"Restored at: {now.strftime('%Y-%m-%d %H:%M:%S')}"
                        )
                    )
            silence_start = None
            alert_sent = False

        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
