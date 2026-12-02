from fastapi import APIRouter,Depends,HTTPException,status,Query
from sqlalchemy import select,or_
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.config import settings
from app.core.rate_limit import registry_throttle
from app.models.ship_registry import RegistryShip
from app.schemas.ship_registry import RegistryShipOut
from app.services.vessel_api import fetch_ships,save_ships
from app.database import get_db
from app.models.user import User
from app.models.vessel import Vessel
from app.schemas.vessel import VesselOut,VesselUpdate


router=APIRouter(prefix="/vessels",tags=["vessels"])

def get_user_vessel_or_404(
        vessel_id:int,
        db:Session=Depends(get_db),
        current_user:User=Depends(get_current_user)
):
    query=select(Vessel).where(Vessel.id==vessel_id,Vessel.user_id==current_user.id)
    selected_vessel=db.scalar(query)
    
    if selected_vessel is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Vessel not found")
    return selected_vessel


@router.get("/registry",response_model=list[RegistryShipOut])
def search_registry(
    q:str=Query(min_length=3,max_length=100),
    current_user:User=Depends(get_current_user),
    db:Session=Depends(get_db)
):
    """Ships in the catalogue for a name or IMO asks vesselapi only when the catalogue has none"""
    text=q.strip()
    if len(text) < 3:
        return []
    query=select(RegistryShip).where(or_(RegistryShip.name.ilike(f"%{text}%"),RegistryShip.imo == text)).order_by(RegistryShip.name).limit(20)
    ships=db.scalars(query).all()
    key=f"registry:{current_user.id}"
    if not ships and settings.vessel_data_api and not registry_throttle.retry_after(key,settings.registry_searches_per_hour):
        registry_throttle.record_failure(key)
        save_ships(db,fetch_ships(text))
        ships=db.scalars(query).all()
    return ships

@router.get("",response_model=list[VesselOut])
def list_vessels(current_user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    query=select(Vessel).where(Vessel.user_id==current_user.id).order_by(Vessel.name)
    return db.scalars(query).all()

@router.patch("/{vessel_id}",response_model=VesselOut)
def update_vessel(
    vessel_in:VesselUpdate,
    vessel:Vessel=Depends(get_user_vessel_or_404),
    db:Session=Depends(get_db)
):
    update_data=vessel_in.model_dump(exclude_unset=True)
    if "name" in update_data and update_data["name"] is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,detail="Name cannot be null")
    for key,value in update_data.items():
        setattr(vessel,key,value)
    db.commit()
    db.refresh(vessel)
    return vessel