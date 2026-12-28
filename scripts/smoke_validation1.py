"""Start each Validation 1 skeleton briefly and check its status route."""

from pathlib import Path
import os
import subprocess
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
SERVICES = [
    ("mohamed-amine-jery/accreditation-service", "accreditation", 18081),
    ("rayen-haddad/consultation-service", "consultation", 18082),
    ("chahine-tabbabi/medical-record-service", "records", 18083),
    ("firas-khatib/emergency-service", "emergencies", 18085),
    ("equipe/notification-service", "notifications", 18086),
]


for relative, context, port in SERVICES:
    directory = ROOT / "Backend" / relative
    jars = sorted((directory / "target").glob("*-SNAPSHOT.jar"))
    if len(jars) != 1:
        raise RuntimeError(f"Build the service first: {relative}")
    env = dict(os.environ, PORT=str(port))
    process = subprocess.Popen(
        ["java", "-jar", str(jars[0])],
        cwd=directory,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )
    try:
        deadline = time.monotonic() + 35
        url = f"http://127.0.0.1:{port}/api/{context}/status"
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"{relative}: exited with {process.returncode}")
            try:
                with urllib.request.urlopen(url, timeout=1) as response:
                    body = response.read().decode()
                    if response.status == 200 and '"status":"UP"' in body:
                        print(f"OK {relative}: {url}")
                        break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.4)
        else:
            raise RuntimeError(f"{relative}: no successful status response")
    finally:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
