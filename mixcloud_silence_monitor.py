#!/usr/bin/env python3
"""
BabylonRadio Off-Air & Silence Monitor
=======================================
Emails you when:
  1. Your Mixcloud channel goes OFF AIR (no live stream found)
  2. Your stream is LIVE but SILENT for more than 90 seconds (dead air)
  3. The stream comes BACK (recovery email)

Requirements:
  - ffmpeg installed and in PATH: https://ffmpeg.org/download.html

Setup:
  1. Fill in the CONFIGURATION section below (3 things)
  2. Save as: babylon_monitor.py
  3. Run:  py babylon_monitor.py
     (leave the window open — that's the monitor running)
"""

import subprocess
import re
import time
import smtplib
import ssl
import logging
import sys
import urllib.request
from datetime import datetime
from email.mime.text import MIMEText

# ==================== CONFIGURATION ====================

# 1. Your normal Mixcloud live page URL (or just your username)
MIXCLOUD_URL = "https://www.mixcloud.com/live/username/"

# 2. Email addresses
EMAIL_FROM = "sender mail"
EMAIL_TO = [
    "first receiver",
    "second receiver",
]

# 3. Your 16-char Gmail App Password (Google Account > Security > App passwords)
EMAIL_APP_PASSWORD = "Your_16_character_password_without_apaces_should_be_16"

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

# --- Tuning (defaults are fine) ---
SILENCE_THRESHOLD_DB = -50.0     # dB: below this counts as silence
SILENCE_TRIGGER_SECONDS = 90     # alert after this much continuous silence
CHECK_INTERVAL_SECONDS = 15      # how often the stream is sampled
SAMPLE_DURATION_SECONDS = 5      # length of each audio sample
OFFAIR_CONFIRM_CHECKS = 2        # must fail this many checks before "off air" alert
# ========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)


def resolve_hls_url(mixcloud_url: str):
    """Turn the simple Mixcloud page URL into the actual live .m3u8 stream URL.
    Returns None if the channel is not currently live."""
    url = mixcloud_url.strip()
    if "mixcloud.com" not in url:
        url = f"https://www.mixcloud.com/live/{url.strip('/')}/"
    elif "/live/" not in url:
        username = url.rstrip("/").split("/")[-1]
        url = f"https://www.mixcloud.com/live/{username}/"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore")
        page = page.replace("\\/", "/")
        match = re.search(r"https://[^\s\"']+?\.m3u8[^\s\"']*", page)
        return match.group(0) if match else None
    except Exception as e:
        logging.error(f"Could not load Mixcloud page: {e}")
        return None


def get_mean_volume(stream_url: str):
    """Sample a few seconds of the stream.
    Returns mean volume in dB, or None if the stream itself is unreachable."""
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "info",
        "-i", stream_url,
        "-t", str(SAMPLE_DURATION_SECONDS),
        "-af", "volumedetect",
        "-f", "null", "-"
    ]
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, timeout=SAMPLE_DURATION_SECONDS + 15
        )
        match = re.search(r"mean_volume:\s+(-?\d+\.\d+)\s+dB", result.stdout)
        if match:
            return float(match.group(1))
        return None  # connected but no audio parsed = stream problem
    except subprocess.TimeoutExpired:
        return None
    except FileNotFoundError:
        logging.error("ffmpeg not found! Install it and add it to PATH.")
        sys.exit(1)
    except Exception:
        return None


def send_alert(subject: str, body: str):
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
        logging.error("Email failed: authentication error. Check your App Password.")
    except Exception as e:
        logging.error(f"Failed to send email: {e}")


def main():
    if EMAIL_APP_PASSWORD == "PASTE_YOUR_16_CHAR_APP_PASSWORD_HERE":
        print("\nSETUP ERROR: paste your Gmail App Password first.\n")
        sys.exit(1)

    logging.info("=" * 60)
    logging.info("BabylonRadio Off-Air & Silence Monitor started")
    logging.info(f"Watching: {MIXCLOUD_URL}")
    logging.info(f"Dead-air alert after {SILENCE_TRIGGER_SECONDS}s of silence")
    logging.info("=" * 60)

    # One-time test email so you know alerts work
    send_alert("✅ BabylonRadio monitor started",
               f"Monitoring is now active for {MIXCLOUD_URL}\n"
               f"You'll get an email if the stream goes off air or is silent "
               f"for more than {SILENCE_TRIGGER_SECONDS} seconds.\n"
               f"Started at: {datetime.now():%Y-%m-%d %H:%M:%S}")

    hls_url = None
    silence_start = None
    offair_fail_count = 0
    alert_dead_air = False
    alert_off_air = False

    while True:
        now = datetime.now()

        # Re-resolve the live stream URL when we don't have a working one
        if hls_url is None:
            hls_url = resolve_hls_url(MIXCLOUD_URL)
            if hls_url:
                logging.info("Live stream found.")
            else:
                logging.info("Channel not live — will retry.")

        if hls_url is None:
            # -------- OFF AIR path --------
            silence_start = None
            alert_dead_air = False
            offair_fail_count += 1
            if offair_fail_count >= OFFAIR_CONFIRM_CHECKS and not alert_off_air:
                alert_off_air = True
                logging.warning("OFF AIR confirmed")
                send_alert(
                    "🚨 BabylonRadio is OFF AIR",
                    f"No live stream found on your Mixcloud channel.\n\n"
                    f"Page: {MIXCLOUD_URL}\n"
                    f"Detected at: {now:%Y-%m-%d %H:%M:%S}\n\n"
                    f"Check OBS (is it streaming?) and PlayIt Live."
                )
        else:
            # -------- LIVE path: sample the audio --------
            volume = get_mean_volume(hls_url)

            if volume is None:
                # Stream URL died — drop it and treat like off-air next round
                logging.warning("Stream unreachable — re-checking...")
                hls_url = None
                offair_fail_count += 1
            else:
                offair_fail_count = 0
                if alert_off_air:
                    alert_off_air = False
                    send_alert("✅ BabylonRadio is back ON AIR",
                               f"Live stream detected again.\n"
                               f"Restored at: {now:%Y-%m-%d %H:%M:%S}")

                logging.info(f"Volume: {volume:.1f} dB")

                if volume <= SILENCE_THRESHOLD_DB:
                    if silence_start is None:
                        silence_start = now
                        logging.warning("Silence detected — starting timer...")
                    else:
                        elapsed = (now - silence_start).total_seconds()
                        logging.warning(f"Silent for {int(elapsed)}s...")
                        if elapsed >= SILENCE_TRIGGER_SECONDS and not alert_dead_air:
                            alert_dead_air = True
                            send_alert(
                                "🚨 BabylonRadio DEAD AIR — silent over 90s",
                                f"Your stream is LIVE but has been silent for "
                                f"{int(elapsed)} seconds.\n\n"
                                f"Page: {MIXCLOUD_URL}\n"
                                f"Detected at: {now:%Y-%m-%d %H:%M:%S}\n\n"
                                f"Audio is reaching Mixcloud but there's no sound — "
                                f"check PlayIt Live and your audio chain."
                            )
                else:
                    if silence_start is not None:
                        elapsed = (now - silence_start).total_seconds()
                        logging.info(f"Audio restored after {int(elapsed)}s of silence")
                        if alert_dead_air:
                            send_alert("✅ Sound is back",
                                       f"Audio restored after {int(elapsed)}s of silence.\n"
                                       f"Restored at: {now:%Y-%m-%d %H:%M:%S}")
                    silence_start = None
                    alert_dead_air = False

        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
