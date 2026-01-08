PORTAL_URL = "https://www.arcgis.com"
FEATURE_LAYER_URL = "https://services.arcgis.com/YOUR_ORG_ID/ArcGIS/rest/services/YOUR_SERVICE/FeatureServer/0"

USERNAME = "swapnanaresh"
PASSWORD = "Swapnanaresh@14"

ID_FIELD = "id"
LAST_UPDATED_FIELD = "last_updated"
CSV_FILE = "test_data.csv"
STATE_FILE = "local_state.json"


#create_csv.py

import csv
from datetime import datetime

data = [
    {"id": 1, "name": "Test A", "status": "new", "last_updated": datetime.utcnow().isoformat()},
    {"id": 2, "name": "Test B", "status": "new", "last_updated": datetime.utcnow().isoformat()},
]

pd.DataFrame(data).to_csv("test_data.csv", index=False)
print("CSV created")


#esri_client.py
from arcgis.gis import GIS
from arcgis.features import FeatureLayer
from config import PORTAL_URL, USERNAME, PASSWORD, FEATURE_LAYER_URL

def get_feature_layer():
    gis = GIS(PORTAL_URL, USERNAME, PASSWORD)
    return FeatureLayer(FEATURE_LAYER_URL, gis=gis)

#local_store.py

import json
from config import STATE_FILE

def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return {"last_sync": "1970-01-01T00:00:00", "ids": []}

def save_state(last_sync, ids):
    with open(STATE_FILE, "w") as f:
        json.dump({"last_sync": last_sync, "ids": list(ids)}, f, indent=2)

#sync_manager.py

import csv
from config import CSV_FILE, ID_FIELD, LAST_UPDATED_FIELD
from local_store import load_state, save_state

def compute_deltas():
    state = load_state()
    last_sync = state["last_sync"]
    known_ids = set(state["ids"])

    df = pd.read_csv(CSV_FILE)

    adds = df[~df[ID_FIELD].isin(known_ids)]
    updates = df[df[LAST_UPDATED_FIELD] > last_sync]
    deletes = known_ids - set(df[ID_FIELD])

    save_state(df[LAST_UPDATED_FIELD].max(), set(df[ID_FIELD]))

    return adds, updates, deletes

#main.py

from esri_client import get_feature_layer
from sync_manager import compute_deltas

def run():
    layer = get_feature_layer()
    adds, updates, deletes = compute_deltas()

    if not adds.empty:
        layer.edit_features(adds=[{"attributes": r.to_dict()} for _, r in adds.iterrows()])

    if not updates.empty:
        layer.edit_features(updates=[{"attributes": r.to_dict()} for _, r in updates.iterrows()])

    if deletes:
        layer.edit_features(deletes=",".join(map(str, deletes)))

    print(f"Adds={len(adds)}, Updates={len(updates)}, Deletes={len(deletes)}")

if __name__ == "__main__":
    run()


