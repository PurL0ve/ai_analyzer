from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.exc import SQLAlchemyError

import analyzer
import jd_extractor

from database import get_db
from models import AnalysisHistory
from schemas import (
    AnalyzeRequest,
    AnalyzeJDRequest,
    ExtractJDRequest,
    HistoryResponse,
    ResponseModel,
)

router = APIRouter()

@router.post(
      "/extract-jd",
      response_model = ResponseModel
      )
def extract_jd(request: ExtractJDRequest):
    jd = request.jd
    if not jd.strip():
        raise HTTPException(status_code=400, detail="JD不能为空")

    sections = jd_extractor.extract_jd_sections(jd)
    if sections is None:
        raise HTTPException(status_code=502, detail="JD技能提取失败")

    return ResponseModel(
        code=200,
        message="success",
        data={"required_skills": sections["required_skills"]},
    )

# 分析简历接口
@router.post(
      "/analyze",
      response_model = ResponseModel
      )
def analyze_resume(
   request:AnalyzeRequest,
   db = Depends(get_db)
   ):
    if (
        not request.position.strip()
        or not any(skill.strip() for skill in request.user_skills)
        or not any(skill.strip() for skill in request.required_skills)
    ):
        raise HTTPException(
            status_code=400,
            detail="岗位名称、我的技能和岗位要求不能为空"
        )
    try:
      result = analyzer.analyze(
        request.user_skills,
        request.required_skills
    ) 
    except Exception:
      raise HTTPException(
          status_code = 500,
          detail = "分析服务异常"
       )
    history = AnalysisHistory(
       position = request.position,
       user_skills = ",".join(request.user_skills),
       required_skills = ",".join(request.required_skills),
       rate = result["rate"],
       source = "manual"
    )
    try: 
        db.add(history)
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
       data = result
    )


# 获取分析历史接口
@router.get(
   "/history",
   response_model = ResponseModel
)
def get_history(db = Depends(get_db)):
   try:
      result = db.query(AnalysisHistory).all()
   except SQLAlchemyError:
      raise HTTPException(
         status_code=500,
         detail="历史记录查询失败"
      )
   histories = [
      HistoryResponse.model_validate(item)
      for item in result
   ]
   return ResponseModel(
      code = 200,
      message = "success",
      data = histories
   )

# 分析JD接口
@router.post(
      "/analyze-jd",
      response_model = ResponseModel
      )
def analyze_jd(
   request:AnalyzeJDRequest,
   db = Depends(get_db)
   ):

   if request.jd.strip() == "":
      raise HTTPException(
         status_code = 400,
         detail = "JD不能为空"
      )
   if request.position.strip() == "":
      raise HTTPException(
         status_code = 400,
         detail = "岗位名称不能为空"
      )
   
   sections = jd_extractor.extract_jd_sections(request.jd)
   if sections is None:
      raise HTTPException(
         status_code = 502,
         detail = "JD技能提取失败"
      )
   required_skills = sections["required_skills"]

   if required_skills == []:
      raise HTTPException(
         status_code = 400,
         detail = "未提取到技能，请手填岗位要求后点『开始分析』"
      )
   
   result = analyzer.analyze(request.user_skills,required_skills)

   history = AnalysisHistory(
      position = request.position,
      user_skills = ",".join(request.user_skills),
      required_skills = ",".join(required_skills),
      rate = result["rate"],
      source = "jd"
   )

   try:
      db.add(history)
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
      data = result
   )

@router.post(
   "/extract-jd-sections",
   response_model = ResponseModel
)
def extract_jd_sections_route(
   request:ExtractJDRequest,
   ):
   if request.jd.strip() == "":
      raise HTTPException(
         status_code = 400,
         detail = "JD不能为空"
      )
   sections = jd_extractor.extract_jd_sections(request.jd)

   if sections is None:
      raise HTTPException(
         status_code = 502,
         detail = "JD技能提取失败"
      )
   return ResponseModel(
      code = 200,
      message = "success",
      data = sections
   )