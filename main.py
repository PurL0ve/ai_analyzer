import analyzer

from fastapi import FastAPI, Depends ,HTTPException, Request
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

from database import get_db
from models import AnalysisHistory,CompareSnapshot,SavedJob,ProfileVersion
from schemas import HistoryResponse

from sqlalchemy.exc import SQLAlchemyError
from schemas import ResponseModel

import jd_extractor

from uuid import UUID

import pymupdf

import hashlib
import re
import math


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

class SaveCompareSnapshotRequest(BaseModel):
   snapshot: dict

class SaveJobRequest(BaseModel):
   id: str
   jd: str
   position: str = Field(max_length = 100)
   city: str = Field(default="",max_length = 100)
   source: str
   requiredSkills: str

class ProfileEvidence(BaseModel):
   summary: str
   source: str

class ProfileVersionRequest(BaseModel):
   excerpt: str
   item: str
   source: str
   skills: list[str]
   evidence: dict[str, ProfileEvidence]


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


@app.post(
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

@app.get(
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


@app.post(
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

@app.get(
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
@app.get(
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

@app.post(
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

def tokenize(text):
    items = re.findall("[\u4e00-\u9fff]+|[A-Za-z0-9]+", text)
    result = []
    for item in items:
        data = re.findall("[\u4e00-\u9fff]",item)
        if(data):
            starts = range(0, len(item) - 1)
            for start in starts:
              result.append(item[start:start + 2])
        else:
          result.append(item)
    return result

def term_frequency(tokens, term):
	count = 0
	for token in tokens:
		if (token == term):
			count += 1
	return count


def document_frequency(documents, term):
     count = 0
     for document in documents:
          if(term in document):
            count += 1
     return count


def inverse_document_frequency(documents, term):
     df = document_frequency(documents, term)
     N = len(documents)
     return math.log(1 + (N - df + 0.5) / (df + 0.5))


def average_document_length(documents):
     if len(documents) == 0:
        return 0
     total_length = len(documents)
     total_tokens = 0
     for document in documents:
          total_tokens += len(document)
     return total_tokens / total_length


def bm25_term_source(document, documents, term):
     k1 = 1.2
     b = 0.75
     if len(documents) == 0:
        return 0

     tf = term_frequency(document, term)
     if tf == 0:
        return 0

     dl = len(document)

     avdl = average_document_length(documents)
     if avdl == 0:
        return 0

     idf = inverse_document_frequency(documents, term)

     return (idf*((tf * (k1 + 1)) / (tf + k1 * (1 - b + (b * (dl / avdl)) ))))

def bm25_source(document, documents, query_tokens):
    score = 0
    for query_token in query_tokens:
        score += bm25_term_source(document, documents, query_token)
    return score
def get_score(candidate):
	return candidate["score"]


def bm25_search(chunks, query):
	documents = []
	for chunk in chunks:
		doc = tokenize(chunk["text"])
		documents.append(doc)
	query_tokens = tokenize(query)
	results = []
	for i in range(len(chunks)):
		score = bm25_source(documents[i], documents, query_tokens)
		if (score > 0):
			results.append({
				"docId": chunks[i]["docId"],
				"page": chunks[i]["page"],
				"chunkNo": chunks[i]["chunkNo"],
				"text": chunks[i]["text"],
				"score": score
			})
	return sorted(results, key = get_score, reverse = True)[0 : 5]

def read_pdf(file_bytes, doc_id):
    with pymupdf.open(stream=file_bytes) as doc:
        chunks = []

        for page in doc:
            text = page.get_text()
            for start in range(0, len(text), 180):
                chunk_text = text[start:start + 180]
                chunk = {
                    "docId": doc_id,
                    "page": page.number + 1,
                    "chunkNo": len(chunks) + 1,
                    "text": chunk_text,
                }
                chunks.append(chunk)

        return {
            "pageCount": doc.page_count,
            "chunks": chunks,
        }


@app.post("/rag/documents")
async def readDocuments(request: Request):
    pdf_bytes = await request.body()
    doc_id = hashlib.sha256(pdf_bytes).hexdigest()
    try:
        result = read_pdf(pdf_bytes, doc_id)
    except pymupdf.FileDataError:
        raise HTTPException(
           status_code = 400,
           detail = "无法解析 PDF，请上传可读取的 PDF 文件"
        )
    byteCount = len(pdf_bytes)
    return {
        "byteCount": byteCount,
        "pageCount": result["pageCount"],
        "doc_id": doc_id,
        "chunks": result["chunks"],
    }

@app.post("/rag/search")
async def search(request: Request):
    query = await request.json()
    chunks = query["chunks"]

    if query["query"].strip() == "":
        raise HTTPException(
           status_code = 400,
           detail = "请输入查询词"
        )

    if len(chunks) == 0:
        raise HTTPException(
           status_code = 400,
           detail = "请先上传 PDF 文件"
        )
    results = bm25_search(chunks, query["query"])
    return {
        "results": results
    }
