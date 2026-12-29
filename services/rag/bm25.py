import re
import math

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