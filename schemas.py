from pydantic import BaseModel
from datetime import datetime
from typing import Any
from pydantic import Field


class HistoryResponse(BaseModel):
  id: int
  position: str
  user_skills: str
  required_skills: str
  rate: float
  created_time: datetime | None
  source: str | None
  class Config:
    from_attributes = True


class ResponseModel(BaseModel):
  code: int
  message: str
  data: Any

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

class RagAnswerRequest(BaseModel):
    query: str
    chunks: list[dict]

# 分析JD请求模型
class AnalyzeJDRequest(BaseModel):
   jd:str
   user_skills: list[str]
   position: str

# 提取JD请求模型
class ExtractJDRequest(BaseModel):
   jd:str