import analyzer
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import get_db
from sqlalchemy.exc import SQLAlchemyError
import jd_extractor
from schemas import ResponseModel, HistoryResponse

from services.rag import rag_answer
from services.rag.pdf_parser import (
    is_toc_line,
    remove_toc_lines,
    normalize_margin_line,
    get_margin_lines,
    find_repeated_margin_lines,
    remove_repeated_margin_lines,
    is_margin_page_number,
    read_pdf,
    split_page_text,
)
from services.rag.bm25 import (
    tokenize,
    term_frequency,
    document_frequency,
    inverse_document_frequency,
    average_document_length,
    bm25_term_source,
    bm25_source,
    get_score,
    bm25_search,
)
from schemas import (
    AnalyzeRequest,
    PositionRequirements,
    CompareRequest,
    SaveCompareSnapshotRequest,
    SaveJobRequest,
    ProfileEvidence,
    ProfileVersionRequest,
    RagAnswerRequest,
    AnalyzeJDRequest,
    ExtractJDRequest,
)

from routers import analysis
from routers.analysis import (
    extract_jd,
    analyze_resume,
    get_history,
    analyze_jd,
    extract_jd_sections_route,
)
from routers import compare
from routers.compare import (
    compare_positions,
    save_compare_snapshot,
    list_compare_snapshots,
)
from routers import jobs
from routers.jobs import (
    save_job,
    list_saved_jobs,
)
from routers import profile
from routers.profile import (
    list_profile_versions,
    save_profile_version,
)
from routers import rag
from routers.rag import (
  readDocuments, 
  search, 
  answer
)
app = FastAPI()

# 跨域配置
app.add_middleware(
   CORSMiddleware,
   allow_origins=["http://localhost:5173"],
   allow_credentials=True,
   allow_methods=["*"],
   allow_headers=["*"],
) 


app.include_router(analysis.router)
app.include_router(compare.router)
app.include_router(jobs.router)
app.include_router(profile.router)
app.include_router(rag.router)
