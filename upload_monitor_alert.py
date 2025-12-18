import psutil
import time
import json
import smtplib
from datetime import datetime
from email.mime.text import MIMEText

# ================= CONFIG =================
INTERVAL = 3
UPLOAD_THRESHOLD = 500 * 1024  # 500 KB
LOG_FILE = "upload_log.txt"

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_SENDER = "jthakshanmithum2021@gmail.com"
EMAIL_PASSWORD = "nvtueruotdkauylw"
EMAIL_RECEIVER = "jthakshanmithum2021@gmail.com"
ALERT_COOLDOWN = 60  # seconds
# ==========================================

print("[+] Kali Linux Upload Monitor Started")
print("[+] Email alert enabled")
print("[+] Press CTRL+C to stop\n")

prev_sent = psutil.net_io_counters().bytes_sent
last_email_time = 0


def send_email_alert(entry):
    global last_email_time
    now = time.time()

    if now - last_email_time < ALERT_COOLDOWN:
        return

    msg = MIMEText(json.dumps(entry, indent=2))
    msg["Subject"] = " Upload Detected Alert"
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECEIVER

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        last_email_time = now
        print("[+] Email alert sent")
    except Exception as e:
        print("[-] Email alert failed:", e)


while True:
    time.sleep(INTERVAL)

    net = psutil.net_io_counters()
    delta_sent = net.bytes_sent - prev_sent
    prev_sent = net.bytes_sent

    if delta_sent < UPLOAD_THRESHOLD:
        continue

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for conn in psutil.net_connections(kind="inet"):
        if conn.status != psutil.CONN_ESTABLISHED:
            continue
        if not conn.pid or not conn.raddr:
            continue

        try:
            proc = psutil.Process(conn.pid)
            pname = proc.name()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

        entry = {
            "timestamp": timestamp,
            "pid": conn.pid,
            "process": pname,
            "local": f"{conn.laddr.ip}:{conn.laddr.port}",
            "remote": f"{conn.raddr.ip}:{conn.raddr.port}",
            "uploaded_kb": round(delta_sent / 1024, 2)
        }

        # ---- Terminal Alert ----
        print("\a")
        print("=" * 60)
        print("UPLOAD ALERT DETECTED")
        print(json.dumps(entry, indent=2))
        print("=" * 60)

        # ---- File Log ----
        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(entry) + "\n")

        # ---- Email Alert ----
        send_email_alert(entry)

        break
