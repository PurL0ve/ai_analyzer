from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.exc import SQLAlchemyError
from uuid import UUID

from database import get_db
from models import SavedJob
from schemas import SaveJobRequest, ResponseModel

router = APIRouter()

@router.post(
   "/saved-jobs",
   response_model = ResponseModel
)
def save_job(
   request: SaveJobRequest,
   db = Depends(get_db),
   ):
   try:
      standard_id = str(UUID(request.id))
   except ValueError:
      raise HTTPException(
         status_code = 422,
         detail = "岗位 ID 格式错误"
      )
   job_record = SavedJob(
      job_id = standard_id,
      jd = request.jd,
      position = request.position,
      city = request.city,
      source = request.source,
      required_skills = request.requiredSkills
   )
   try:
      db.add(job_record)
      db.commit()
   except SQLAlchemyError:
      db.rollback()
      raise HTTPException(
         status_code = 500,
         detail = "数据库保存失败"
      )
   return ResponseModel(
      code = 200,
      message = "success",
      data = {
         "id": standard_id,
      }
   )

@router.get(
   "/saved-jobs"
)
def list_saved_jobs(
   db = Depends(get_db),
):
   records = db.query(SavedJob).all()

   jobs = []

   for record in records:
      jobs.append({
         "id": record.job_id,
         "jd": record.jd,
         "position": record.position,
         "city": record.city,
         "source": record.source,
         "requiredSkills": record.required_skills,
      })
   return {
      "jobs": jobs
   }