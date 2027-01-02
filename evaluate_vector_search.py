from pathlib import Path
import hashlib
from services.rag.pdf_parser import read_pdf
from sentence_transformers import SentenceTransformer
from services.rag.vector_search import vector_search
file_path = Path("D:/AI全栈学习/AI+全栈学习/91_attachments/ABB_AN511_RevA_CN.pdf")

if not file_path.is_file():
   raise FileNotFoundError("文件不存在")

pdf_bytes = file_path.read_bytes()

doc_id = hashlib.sha256(pdf_bytes).hexdigest()

result = read_pdf(pdf_bytes, doc_id)

chunks = result["chunks"]

texts = [chunk["text"] for chunk in chunks]
query = "ABB 示例中，E530_EC_0 轴的原点开关距离负向机械行程端点多少毫米？"

model = SentenceTransformer(
    "BAAI/bge-small-zh-v1.5",
    device="cpu"
)

query_vector = model.encode(query)
chunk_vectors = model.encode(texts)

results = vector_search(chunks, chunk_vectors, query_vector, top_k = 5)
print(len(results))
for result in results:
    print(result["page"], result["chunkNo"], result["score"], result["text"])