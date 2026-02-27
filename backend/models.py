from typing import List
from sqlmodel import SQLModel, Field, create_engine
from pydantic import BaseModel

# ── API Schemas (Pydantic) ──

class StrokeSchema(BaseModel):
    points_json: str
    color_bgr: str
    thickness: int
    is_shape: bool = False
    shape_type: str | None = None

class SlideSchema(BaseModel):
    session_name: str
    index: int
    text: str = ""
    strokes: List[StrokeSchema] = []

# ── Database Models (SQLModel) ──

class SlideRecord(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_name: str
    text: str = ""
    index: int

class StrokeRecord(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    slide_id: int = Field(foreign_key="sliderecord.id")
    
    points_json: str
    color_bgr: str
    thickness: int
    is_shape: bool = False
    shape_type: str | None = None

# ── Database Initialization ──

sqlite_url = "sqlite:///./aircanvas.db"
engine = create_engine(sqlite_url)

def init_db():
    SQLModel.metadata.create_all(engine)
