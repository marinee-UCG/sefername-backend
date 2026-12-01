from pydantic import BaseModel,ConfigDict,Field,field_validator
from datetime import date
from app.schemas.vessel import VesselCreate,VesselOut
from app.schemas.port import PortOut



# About 10 km: enough to draw a flight on a chart, too coarse to find a home
DEPARTURE_DECIMALS=1

class Departure(BaseModel):
    """Where the journey to the ship began. The server rounds the position before it is kept."""
    city:str=Field(min_length=1,max_length=100)
    lat:float=Field(ge=-90,le=90)
    lon:float=Field(ge=-180,le=180)

    @field_validator("city")
    @classmethod
    def named(cls,value:str) -> str:
        value=value.strip()
        if not value:
            raise ValueError("The city needs a name.")
        return value

    @field_validator("lat","lon")
    @classmethod
    def rounded(cls,value:float) -> float:
        return round(value,DEPARTURE_DECIMALS)

class ContractCreate(BaseModel):

    company:str=Field(min_length=1,max_length=100)
    rank:str=Field(min_length=1,max_length=50)
    start_date:date
    end_date:date | None= None
    planned_end_date:date |None = None
    vessel_id:int |None = None
    vessel:VesselCreate | None = None
    sign_on_port_id:int | None =None
    departure:Departure | None =None

class ContractOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)

    id:int
    company:str
    rank:str
    start_date:date
    end_date:date | None
    vessel:VesselOut
    planned_end_date:date | None
    has_service_doc:bool
    sign_on_port:PortOut| None
    departure:Departure | None

class ContractUpdate(BaseModel):
    company:str | None=Field(default=None,min_length=1,max_length=100)
    rank:str | None=Field(default=None,min_length=1,max_length=50)
    start_date:date |None = None
    end_date:date | None= None
    planned_end_date:date |None = None
    sign_on_port_id:int | None =None
    # null removes it
    departure:Departure | None =None



