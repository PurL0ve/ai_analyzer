from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.exc import SQLAlchemyError
from uuid import UUID

import analyzer

from database import get_db
from models import CompareSnapshot
from schemas import CompareRequest, SaveCompareSnapshotRequest, ResponseModel

router = APIRouter()

@router.post(
   "/compare",
   response_model = ResponseModel
)
def compare_positions(
   request:CompareRequest
   ):
   if not any(skill.strip() for skill in request.user_skills):
      raise HTTPException(
         status_code = 400,
         detail = "我的技能不能为空"
      )

   if len(request.positions) != 2:
      raise HTTPException(
         status_code = 400,
         detail = "必须提供两个岗位进行比较"
      )

   results = []
   
   for position in request.positions:
      if position.position.strip() == "":
         raise HTTPException(
            status_code = 400,
            detail = "岗位名称不能为空"
         )
      if not any(skill.strip() for skill in position.required_skills):
         raise HTTPException(
            status_code = 400,
            detail = "所需技能不能为空"
         )

      result = analyzer.analyze(
            request.user_skills,
            position.required_skills
         )
      results.append({
         "position": position.position,
         "matched": result["matched"],
         "missing": result["missing"],
         "rate": result["rate"],
         "matched_options": result["matched_options"],
      })
   return ResponseModel(
      code = 200,
      message = "success",
      data = results
   )


@router.post(
   "/compare-snapshot"
)
def save_compare_snapshot(
   request: SaveCompareSnapshotRequest,
   db = Depends(get_db),
   ):
   snapshot_id = request.snapshot.get("id")
   if snapshot_id is None:
      raise HTTPException(
         status_code = 422,
         detail = "缺少快照 ID"
      )

   if not isinstance(snapshot_id, str):
      raise HTTPException(
         status_code = 422,
         detail = "快照 ID 必须是字符串"
      )

   try:
      standard_id = str(UUID(snapshot_id))
   except ValueError:
         raise HTTPException(
            status_code = 422,
            detail = "快照 ID 格式错误"
         )
   if standard_id != snapshot_id:
      raise HTTPException(
         status_code = 422,
         detail = "快照 ID 必须使用带连字符的小写格式"
      )

   snapshot_record = CompareSnapshot(
      snapshot_id = snapshot_id,
      snapshot_json = request.snapshot
   )

   try:
      db.add(snapshot_record)
      db.commit()
   except SQLAlchemyError:
      db.rollback()
      raise HTTPException(
         status_code = 500,
         detail = "数据库保存失败"
      )
   return {
      "snapshot_id": snapshot_id
   }

@router.get(
   "/compare-snapshot"
)
def list_compare_snapshots(
   db = Depends(get_db),
):
   records = db.query(CompareSnapshot).all()

   snapshots = []

   for record in records:
      snapshots.append(record.snapshot_json)

   return {
      "snapshots": snapshots
   }