import math
def cosine_similarity(vec1, vec2):
    if len(vec1) == 0 or len(vec2) == 0:
        raise ValueError("向量不能为空")
    if len(vec1) != len(vec2):
        raise ValueError("向量长度必须相同")

    dot_product = 0
    norm1 = 0
    norm2 = 0

    for i in range(len(vec1)):
        dot_product += vec1[i] * vec2[i]
        norm1 += vec1[i] ** 2
        norm2 += vec2[i] ** 2

    norm1 = math.sqrt(norm1)
    norm2 = math.sqrt(norm2)
    if norm1 == 0 or norm2 == 0:
        raise ValueError("向量的范数不能为零")

    return dot_product / (norm1 * norm2)

def get_score(result):
    return result["score"]

def vector_search(chunks, chunk_vectors, query_vector, top_k = 5):
    if len(chunks) == 0:
        raise ValueError("原始文档片段列表不能为空")
    if len(chunk_vectors) != len(chunks):
        raise ValueError("文档片段对应的向量的长度必须与原始文档片段列表的长度相同")
    if len(query_vector) == 0:
        raise ValueError("用户问题对应的向量不能为空")
    if top_k <= 0:
        raise ValueError("候选数量必须大于0")

    results = []

    for i in range(len(chunks)):
        similarity = cosine_similarity(chunk_vectors[i], query_vector)
        results.append({
            "docId": chunks[i]["docId"],
            "page": chunks[i]["page"],
            "chunkNo": chunks[i]["chunkNo"],
            "text": chunks[i]["text"],
            "score": similarity
        })
    results = sorted(results, key=get_score, reverse=True)
    results = results[:top_k]
    return results

    


