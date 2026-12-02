from datetime import datetime

from sqlalchemy import DateTime,String,func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped,mapped_column

from app.database import Base

class RegistryShip(Base):
    __tablename__="ship_registry"

    id:Mapped[int]=mapped_column(primary_key=True)
    imo:Mapped[str]=mapped_column(String(7),unique=True,index=True)
    mmsi:Mapped[str | None]=mapped_column(String(9))
    name:Mapped[str]=mapped_column(String(100))
    call_sign:Mapped[str|None]=mapped_column(String(20))
    vessel_type:Mapped[str | None]=mapped_column(String(50))
    flag:Mapped[str | None ]=mapped_column(String(50))
    gt:Mapped[int |None ] = mapped_column()
    dwt:Mapped[int |None ] = mapped_column()
    main_engine:Mapped[str |None ] = mapped_column(String(100))
    kw:Mapped[int |None ] = mapped_column()
    year_built:Mapped[int |None ] = mapped_column()
    length_m:Mapped[float |None ] = mapped_column()
    breadth_m:Mapped[float |None ] = mapped_column()
    home_port:Mapped[str | None ]=mapped_column(String(100))
    raw:Mapped[dict] =mapped_column(JSONB)
    fetched_at:Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now(),onupdate=func.now())

