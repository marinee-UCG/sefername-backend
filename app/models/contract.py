from datetime import date

from sqlalchemy import ForeignKey,String
from sqlalchemy.orm import Mapped,mapped_column,relationship

from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from app.models.vessel import Vessel
    from app.models.port import Port


from app.database import Base

class Contract(Base):
    __tablename__="contracts"

    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    vessel_id:Mapped[int]=mapped_column(ForeignKey("vessels.id",ondelete="RESTRICT"),index=True)
    company:Mapped[str]=mapped_column(String(100))
    rank:Mapped[str]=mapped_column(String(50))
    start_date:Mapped[date]
    end_date:Mapped[date | None]
    planned_end_date:Mapped[date |None]
    vessel:Mapped["Vessel"]=relationship()
    sign_on_port:Mapped["Port | None"]=relationship()

    service_doc_path:Mapped[str | None]=mapped_column(String(255))
    sign_on_port_id:Mapped[int | None]=mapped_column(ForeignKey("ports.id",ondelete="RESTRICT"))
    # Where the journey to the ship began: a city and a position rounded to about 10 km (never an address),
    # for the sign-on card. All three or none
    departure_city:Mapped[str | None]=mapped_column(String(100))
    departure_lat:Mapped[float | None]
    departure_lon:Mapped[float | None]
    
    @property
    def departure(self) -> dict | None:
        if self.departure_city is None:
            return None
        return {"city":self.departure_city,"lat":self.departure_lat,"lon":self.departure_lon}

    @departure.setter
    def departure(self,value:dict | None) -> None:
        value=value or {}
        self.departure_city=value.get("city")
        self.departure_lat=value.get("lat")
        self.departure_lon=value.get("lon")

    @property
    def has_service_doc(self) -> bool:
        return self.service_doc_path is not None

