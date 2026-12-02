""" 
- VESSEL INFORMATIONS PULLED FROM VESSELAPI(vesselapi.com) 
- EVERY VESSEL WITH IMO NUMBER SAVED TO THE CATALOGUE
- IF KEY ISNT AVAILABLE OR REQUEST FAILS RETURNS EMPTY LIST AND SEARCH CONTINUES ON THE CATALOGUE
- KEY ISNT WRITTEN ANYWHERE

"""
import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request,urlopen

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from sqlalchemy import func


from app.core.config import settings
from app.models.ship_registry import RegistryShip

SEARCH_URL="https://api.vesselapi.com/v1/search/vessels"
TIMEOUT_SECONDS=10
SEARCH_LIMIT=20

def ship_fields(item:dict) -> dict | None:
    """One ship from a VesselAPI response as our columns; None when it has no usable IMO. """
    if not item.get("imo"):
        return None
    imo=str(item.get("imo"))
    if len(imo) != 7:
        return None
    if not item.get("name"):
        return None
    return {
        "imo":imo,
        "mmsi":str(item.get("mmsi")) if item.get("mmsi") is not None else None,
        "name":item["name"],
        "call_sign":item.get("call_sign"),
        "vessel_type":item.get("vessel_type"),
        "flag":item.get("country"),
        "gt":item.get("gross_tonnage"),
        "dwt":item.get("deadweight_tonnage"),
        "main_engine":item.get("engine_model_name"),
        "kw":item.get("kilowatt_power"),
        "year_built":item.get("year_built"),
        "length_m":item.get("length"),
        "breadth_m":item.get("breadth"),
        "home_port":item.get("home_port"),
        "raw":item
    }

def fetch_ships(query:str) -> list[dict]:
    """Ships VesselAPI finds for a name or a 7-digit IMO;[] when there is no key or the call fails"""
    if not settings.vessel_data_api:
        return []
    if query.isdigit() and len(query) == 7 :
        params={"filter.imo":query}
    else:
        params={"filter.name":query}
    params["pagination.limit"] = SEARCH_LIMIT
    request=Request(f"{SEARCH_URL}?{urlencode(params)}",headers={"Authorization":f"Bearer {settings.vessel_data_api}","User-Agent":"Sefername/1.0"})
    try:
        with urlopen(request,timeout=TIMEOUT_SECONDS) as response:
            data=json.load(response)
    except (URLError,TimeoutError,ValueError,OSError):
        return []
    return data.get("vessels",[])

def save_ships(db:Session,items:list[dict]) -> None:
    """ Add every ship with a usable IMO to the catalogue or refresh it if it is already there"""
    for item in items:
        fields=ship_fields(item)
        if fields is None:
            continue
        statement=insert(RegistryShip).values(**fields).on_conflict_do_update(index_elements=["imo"],set_={**fields,"fetched_at":func.now()})
        db.execute(statement)
    db.commit()



