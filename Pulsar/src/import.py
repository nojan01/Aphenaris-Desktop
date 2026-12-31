"""Read only WeckPilot keys from WebKit storage. No changes to the old app."""
import json
import os
from pathlib import Path
import sqlite3

root = Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share")
db = root/"de.little-tools.weckpilot.linux/localstorage/tauri_localhost_0.localstorage"
keys = ("wecker-app-wecker-app-alarms", "weckpilot-language", "weckpilot-ui-scale",
        "weckpilot-variant", "use24HourFormat", "sleepModeSettings", "preventSleepEnabled")
with sqlite3.connect(db.resolve().as_uri()+"?mode=ro", uri=True) as conn:
    rows = conn.execute("SELECT key,value FROM ItemTable WHERE key IN (?,?,?,?,?,?,?)", keys)
    data = {k: v.decode("utf-16-le") if isinstance(v, bytes) else v for k,v in rows}
out = {"alarms": json.loads(data.get(keys[0],"[]")),
       "language": data.get(keys[1],"auto"), "scale": round(100*float(data.get(keys[2],"1"))),
       "variant": data.get(keys[3],"nebel"), "twelve": data.get(keys[4])=="false",
       "night": json.loads(data.get(keys[5],"{}")), "prevent": data.get(keys[6])=="true"}
print(json.dumps(out))
