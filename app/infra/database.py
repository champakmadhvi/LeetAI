"""SQLAlchemy persistence for jobs and generated artifacts."""
from __future__ import annotations
import os
from datetime import datetime,timezone
from sqlalchemy import create_engine,String,Text,DateTime,JSON,Integer
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,sessionmaker
DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./leetai.db")
engine=create_engine(DATABASE_URL,connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {},pool_pre_ping=True)
SessionLocal=sessionmaker(bind=engine,expire_on_commit=False)
class Base(DeclarativeBase): pass
class JobRecord(Base):
    __tablename__="jobs"
    id:Mapped[str]=mapped_column(String(36),primary_key=True)
    status:Mapped[str]=mapped_column(String(20),default="queued",index=True)
    problem_number:Mapped[int]=mapped_column(Integer)
    language:Mapped[str]=mapped_column(String(20),default="python")
    message:Mapped[str]=mapped_column(Text,default="")
    error:Mapped[str|None]=mapped_column(Text,nullable=True)
    artifacts:Mapped[dict]=mapped_column(JSON,default=dict)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),onupdate=lambda:datetime.now(timezone.utc))
class ArtifactRecord(Base):
    __tablename__="artifacts"
    id:Mapped[str]=mapped_column(String(36),primary_key=True)
    job_id:Mapped[str]=mapped_column(String(36),index=True)
    kind:Mapped[str]=mapped_column(String(40))
    uri:Mapped[str]=mapped_column(Text)
    metadata_json:Mapped[dict]=mapped_column(JSON,default=dict)
def init_db()->None: Base.metadata.create_all(engine)
