import subprocess
import time
import re
import sys
import os

print("Starting Flask application on port 5000...")
flask_proc = subprocess.Popen([sys.executable, "app.py"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
time.sleep(2)

print("Starting Cloudflare secure tunnel to http://127.0.0.1:5000...")
cloudflared_bin = os.path.abspath("cloudflared.exe")
cf_proc = subprocess.Popen(
    [cloudflared_bin, "tunnel", "--url", "http://127.0.0.1:5000"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

public_url = None
for line in iter(cf_proc.stdout.readline, ""):
    sys.stdout.write(line)
    sys.stdout.flush()
    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
    if m and not public_url:
        public_url = m.group(0)
        with open("public_url.txt", "w", encoding="utf-8") as f:
            f.write(public_url)
        print("\n" + "="*70)
        print(f"PUBLIC_URL_ACTIVE: {public_url}")
        print("="*70 + "\n", flush=True)

cf_proc.wait()
flask_proc.kill()
