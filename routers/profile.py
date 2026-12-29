from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.exc import SQLAlchemyError
from database import get_db
from models import ProfileVersion
from schemas import ProfileVersionRequest

router = APIRouter()

@router.get(
   "/profile-versions"
)
def list_profile_versions(
   db = Depends(get_db),
):
   records = db.query(ProfileVersion).order_by(ProfileVersion.id.desc()).limit(2).all()

   profiles = []

   for record in records:
      profiles.append({
         "excerpt": record.excerpt,
         "item": record.item,
         "source": record.source,
         "skills": record.skills,
         "evidence": record.evidence,
      })
   return {
      "current": profiles[0] if len(profiles) >= 1 else None,
      "previous": profiles[1] if len(profiles) >= 2 else None,
   }

@router.post(
   "/profile-versions",
)
def save_profile_version(
   request: ProfileVersionRequest,
   db = Depends(get_db),
   ):
   if (request.excerpt.strip() == ""):
      raise HTTPException(
         status_code = 400,
         detail = "简历短摘不能为空"
      )
   record = ProfileVersion(**request.model_dump())

   try:
      db.add(record)
      db.commit()
   except SQLAlchemyError:
      db.rollback()
      raise HTTPException(
         status_code = 500,
         detail = "档案保存失败"
      )
   return {
      "saved": True
   }