"""Test a staged installation, without using the desktop's data or alarm service."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time

app = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    env = dict(os.environ, XDG_DATA_HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_RUNTIME_DIR=tmp,
               QT_QPA_PLATFORM="offscreen", LC_ALL="de_DE.UTF-8")
    db = root/"de.little-tools.weckpilot.linux/localstorage/tauri_localhost_0.localstorage"
    db.parent.mkdir(parents=True)
    row = dict(id="id1", label="Frühstück", time="07:00", days=["mo","do"], repeatType="recurring")
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE ItemTable (key TEXT, value BLOB)")
        for key,value in [("wecker-app-wecker-app-alarms",json.dumps([row],ensure_ascii=False)),
                          ("weckpilot-variant","holz"),("weckpilot-ui-scale","0.75")]:
            conn.execute("INSERT INTO ItemTable VALUES (?,?)",(key,value.encode("utf-16-le")))
    original = db.read_bytes()
    subprocess.run([app,"--self-test","--test-import"],env=env,cwd=tmp,timeout=18,check=True)
    assert db.read_bytes()==original
    process=subprocess.Popen([app,"--hidden"],env=env,cwd=tmp)
    try:
        for i in range(60):
            if (root/"weckpilot-qt6").is_socket():
                break
            time.sleep(.05)
        assert process.poll() is None, (process.returncode, list(root.iterdir()))
        subprocess.run([app],env=env,cwd=tmp,timeout=4,check=True)
        assert process.poll() is None, (process.returncode, list(root.iterdir()))
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(3)
    print("Import, deduplication and single-instance tests passed")
