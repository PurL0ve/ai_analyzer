from fastapi import APIRouter, HTTPException, Request
import hashlib
import pymupdf
from schemas import RagAnswerRequest
from services.rag.pdf_parser import read_pdf
from services.rag.bm25 import bm25_search
from services.rag import rag_answer

router = APIRouter()

@router.post("/rag/documents")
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

@router.post("/rag/search")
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

@router.post("/rag/answer")
def answer(request: RagAnswerRequest):
    query = request.query
    chunks = request.chunks

    if query.strip() == "":
        raise HTTPException(
           status_code = 400,
           detail = "请输入查询词"
        )
    if len(chunks) == 0:
        raise HTTPException(
           status_code = 400,
           detail = "请先上传 PDF 文件"
        )
    results = bm25_search(chunks, query)
    generated = rag_answer.generate_answer_result(query, results)
    if generated is None:
        raise HTTPException(
           status_code = 502,
           detail = "无法生成答案"
        )
    answerPoints = generated["answerPoints"]
    missing = generated["missing"]

    semantic_result = rag_answer.verify_answer_semantics(answerPoints, query)
    if semantic_result is None:
        raise HTTPException(
           status_code = 502,
           detail = "无法验证答案"
        )
    response = {
      "results": results,
      "answerPoints": semantic_result["answerPoints"],
      "semanticChecks": semantic_result["semanticChecks"]
   }

    if results and not response["answerPoints"]:
        if missing:
            response["refusal"] = f"当前资料不足，无法回答您的问题。需要补充：{missing}"
        else:
            response["refusal"] = "本次回答未通过原文校验，请补充能够直接支持问题的资料。"

    return response