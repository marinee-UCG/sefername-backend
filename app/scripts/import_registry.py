""" Saves the answer of a registered VesselAPI call to the catalogue
Run from the backend folder
        python -m app.scripts.import_registry <file.json>
        
Must added to the gitignore
"""


import json
import sys
from app.services.vessel_api import save_ships
from app.database import SessionLocal




def load_items(path:str) -> list[dict]:
    """Ships from a saved response:The "vessels" list and any ships stored by IMO next to it"""
    with open(path,encoding="utf-8") as f:
        data=json.load(f)
    items=list(data.get("vessels",[]))
    for key,value in data.items():
        if key != "vessels" and isinstance(value,dict):
            items.append(value)
    return items

def main():
    if len(sys.argv) != 2:
        print("Usage: python -m app.scripts.import_registry <file.json>")
        sys.exit(1)
    items=load_items(sys.argv[1])
    with SessionLocal() as db:
        save_ships(db,items)
    print(f"{len(items)} ships read,those with an IMO saved")


if __name__ == "__main__":
    main()
