import analyzer

from fastapi import FastAPI, Depends ,HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from database import get_db
from models import AnalysisHistory
from schemas import HistoryResponse

from sqlalchemy.exc import SQLAlchemyError
from schemas import ResponseModel

import jd_extractor


app = FastAPI()

# 跨域配置
app.add_middleware(
   CORSMiddleware,
   allow_origins=["http://localhost:5173"],
   allow_credentials=True,
   allow_methods=["*"],
   allow_headers=["*"],
) 

# 分析请求模型
class AnalyzeRequest(BaseModel):
  position: str
  user_skills: list[str]
  required_skills: list[str] 


class PositionRequirements(BaseModel):
   position: str
   required_skills: list[str]

class CompareRequest(BaseModel):
   user_skills: list[str]
   positions: list[PositionRequirements]


# 分析JD请求模型
class AnalyzeJDRequest(BaseModel):
   jd:str
   user_skills: list[str]
   position: str

# 提取JD请求模型
class ExtractJDRequest(BaseModel):
   jd:str

# 提取JD技能
@app.post(
      "/extract-jd",
      response_model = ResponseModel
      )
def extract_jd(request:ExtractJDRequest):
   jd = request.jd
   if jd.strip() == "":
      raise HTTPException(
         status_code = 400,
         detail = "JD不能为空"
      )
   required_skills = jd_extractor.extract_required_skills(jd)

   if required_skills is None:
      raise HTTPException(
         status_code=502,
         detail="JD技能提取失败"
      )
   return ResponseModel(
      code = 200,
      message = "success",
      data = {"required_skills":required_skills}
   )

# 分析简历接口
@app.post(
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
@app.get(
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
@app.post(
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

@app.post(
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


@app.post(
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
