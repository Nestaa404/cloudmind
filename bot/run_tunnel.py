import subprocess
import re
import sys
from pathlib import Path

tunnel_url_file = Path(__file__).parent.parent / "tunnel_url.txt"

print("Starting Cloudflare Tunnel...")
print("=" * 50)

# Start cloudflared
process = subprocess.Popen(
    [r"C:\Program Files (x86)\cloudflared\cloudflared.exe", "tunnel", "--url", "http://localhost:5000"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    universal_newlines=True,
    bufsize=1
)

url_saved = False

try:
    for line in process.stdout:
        print(line, end='')
        
        # Extract URL
        if 'trycloudflare.com' in line and not url_saved:
            match = re.search(r'(https://[a-zA-Z0-9-]+\.trycloudflare\.com)', line)
            if match:
                url = match.group(1)
                tunnel_url_file.write_text(url)
                print(f"\n{'='*50}")
                print(f"✓ Tunnel URL saved: {url}")
                print(f"{'='*50}\n")
                url_saved = True
                
except KeyboardInterrupt:
    print("\nStopping tunnel...")
    process.terminate()
    sys.exit(0)
