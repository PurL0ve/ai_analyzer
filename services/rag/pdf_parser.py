import re
import pymupdf

def is_toc_line(line):
	text = line.strip()
	if (re.findall(r"\.{3,}\s*[0-9]+$", text)):
		return True
	return False

def remove_toc_lines(text):
    lines = text.splitlines()
    count = 0
    for line in lines:
        if is_toc_line(line):
            count += 1
    if count < 3:
        return text
    result = []
    for line in lines:
        if not is_toc_line(line) and line.strip() not in ["内容", "目录"]:
            result.append(line)
    return "\n".join(result)

def normalize_margin_line(line):
    line = "".join(line.split())
    return line

def get_margin_lines(text):
    line = text.splitlines()
    six_text = line[:6]
    three_text = line[-3:]

    texts = six_text + three_text
    result = []

    for text in texts:
        text = normalize_margin_line(text)
        if text == "":
            continue
        if text not in result:
            result.append(text)
    return result

def find_repeated_margin_lines(page_texts):
    result = {}
    for page_text in page_texts:
        lines = get_margin_lines(page_text)
        for line in lines:
            if line in result:
                result[line] += 1
            else:
                result[line] = 1
    repeated_lines = []
    for line, count in result.items():
        ratio = count / len(page_texts)
        if count >= 3 and ratio >= 0.6:
            repeated_lines.append(line)
    return repeated_lines

def remove_repeated_margin_lines(text, repeated_lines, page_number = None):
    lines = text.splitlines()
    result = []
    for index, item in enumerate(lines):
        if index < 6 or index >= len(lines) - 3:
            normalized_line = normalize_margin_line(item)
            if is_margin_page_number(lines, index, repeated_lines, page_number) and page_number is not None:
                continue
            if normalized_line in repeated_lines:
                continue
        result.append(item)
    return "\n".join(result)

def is_margin_page_number(lines, index, repeated_lines, page_number):
    if index <= 0 or index >= len(lines) - 1:
        return False
    if lines[index].strip() != str(page_number):
        return False
    normalized_line_before = normalize_margin_line(lines[index - 1])
    normalized_line_after = normalize_margin_line(lines[index + 1])
    if normalized_line_before in repeated_lines and normalized_line_after in repeated_lines:
        return True
    return False

def read_pdf(file_bytes, doc_id):
    with pymupdf.open(stream=file_bytes) as doc:
        chunks = []
        page_texts = []
        for page in doc:
            page_texts.append(page.get_text())
        repeated_lines = find_repeated_margin_lines(page_texts)
        for page in doc:
            text = page_texts[page.number]
            text = remove_repeated_margin_lines(text, repeated_lines, page.number + 1)
            text = remove_toc_lines(text)
            if not text.strip():
                continue
            for chunk_text in split_page_text(text):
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

def split_page_text(text, target_length = 300, overlap_length = 40):
    if target_length <= 0 or overlap_length < 0 or overlap_length >= target_length:
         return []
    start = 0
    arr = []
    
    while start < len(text):
        end = min(start + target_length, len(text))
        if end < len(text):
            search_text = max(start, end - 80)
            allowed_delimiter = ["\n", "。", "！", "？", "；"]
            boundary = -1
            for delimiter in allowed_delimiter:
                position = text.rfind(delimiter, search_text, end)
                if position > boundary:
                    boundary = position
            if boundary != -1:
                end = boundary + 1
        while (
            end < len(text)
            and re.findall(r"[A-Za-z0-9_]", text[end - 1])
            and re.findall(r"[A-Za-z0-9_]", text[end])
        ):
            end += 1

        chunk_text = text[start:end]
        
        if chunk_text:
            arr.append(chunk_text)
        if end == len(text):
            break
        next_start = max(start + 1, end - overlap_length)
        while (
            next_start < end
            and re.findall(r"[A-Za-z0-9_]", text[next_start - 1])
            and re.findall(r"[A-Za-z0-9_]", text[next_start])
        ):
            next_start += 1
        start = next_start
    return arr