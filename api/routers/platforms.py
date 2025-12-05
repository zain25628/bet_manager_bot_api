from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies import get_db
from api.schemas import PlatformCreate, PlatformResponse
from models.Platform import Platform

router = APIRouter()

@router.get("/", response_model=list[PlatformResponse])
def list_platforms(db: Session = Depends(get_db)):
    return db.query(Platform).all()

@router.post("/", response_model=PlatformResponse)
def create_platform(platform: PlatformCreate, db: Session = Depends(get_db)):
    db_platform = Platform(**platform.dict())
    db.add(db_platform)
    db.commit()
    db.refresh(db_platform)
    return db_platform

@router.put("/{platform_id}", response_model=PlatformResponse)
def update_platform(platform_id: int, platform: PlatformCreate, db: Session = Depends(get_db)):
    db_platform = db.query(Platform).filter(Platform.id == platform_id).first()
    if not db_platform:
        raise HTTPException(status_code=404, detail="Platform not found")
    
    for key, value in platform.dict().items():
        setattr(db_platform, key, value)
    
    db.commit()
    db.refresh(db_platform)
    return db_platform

@router.delete("/{platform_id}")
def delete_platform(platform_id: int, db: Session = Depends(get_db)):
    db_platform = db.query(Platform).filter(Platform.id == platform_id).first()
    if not db_platform:
        raise HTTPException(status_code=404, detail="Platform not found")
    
    db.delete(db_platform)
    db.commit()
    return {"message": "Platform deleted"}
