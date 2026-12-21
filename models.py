from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from sqlalchemy.orm import declarative_base
from sqlalchemy import JSON, CHAR, Text, VARCHAR


Base = declarative_base()


class AnalysisHistory(Base):
  __tablename__ = 'analysis_history'
  id = Column(Integer,primary_key=True,autoincrement=True)
  position = Column(String(100))
  user_skills = Column(String(500))
  required_skills = Column(String(500)) 
  rate = Column(Float)
  created_time = Column(DateTime,default=datetime.now)
  source = Column(String(20),nullable=True)

class CompareSnapshot(Base):
  __tablename__ = 'compare_snapshots'
  snapshot_id = Column(CHAR(36),primary_key=True)
  created_time = Column(DateTime,default=datetime.now,nullable=False)
  snapshot_json = Column(JSON,nullable=False)

class SavedJob(Base):
  __tablename__ = 'saved_jobs'
  job_id = Column(CHAR(36),primary_key=True)
  jd = Column(Text)
  position = Column(VARCHAR(100))
  city = Column(VARCHAR(100))
  source = Column(Text)
  required_skills = Column(Text)

class ProfileVersion(Base):
  __tablename__ = 'profile_versions'
  id = Column(Integer,primary_key=True,autoincrement=True)
  excerpt = Column(Text,nullable=False)
  item = Column(Text,nullable=False)
  source = Column(Text,nullable=False)
  skills = Column(JSON,nullable=False)
  evidence = Column(JSON,nullable=False)
