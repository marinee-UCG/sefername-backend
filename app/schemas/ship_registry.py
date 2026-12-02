from pydantic import BaseModel,ConfigDict

class RegistryShipOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)

    imo:str
    name:str
    vessel_type: str | None
    flag: str | None
    main_engine: str | None
    gt: int | None
    dwt: int | None
    kw: int | None
    year_built: int | None
    