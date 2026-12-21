USE ai_analyzer_db;

CREATE TABLE saved_jobs(
   job_id CHAR(36) PRIMARY KEY,
   jd TEXT,
   position VARCHAR(100),
   city VARCHAR(100),
   source TEXT,
   required_skills TEXT
);