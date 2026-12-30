import os
import json
from dotenv import load_dotenv
from openai import (
  OpenAI,
  APITimeoutError,
  APIConnectionError,
  AuthenticationError,
)


# SYSTEM_PROMPT：第一次模型请求使用的提示词，负责根据候选片段生成带引用的回答。
SYSTEM_PROMPT = "通过用户提供的查询词和BM25检索出的候选片段,生成带有引用来源的回答,大模型只能根据BM25检索出的候选片段进行回答,每个回答要点要引用实际候选中的chunkNo,如果候选片段无法支持某个结论,应该省略该结论,如果所有结论都缺乏支持,则返回空的回答要点列表,返回合法JSON对象,answerPoints时对象列表类型,每个要点要包含text,chunkNos这些字段,字段类型分别为string,整数列表,JSON之外不能返回其他文字。回答要点应保留用户问题中的限定条件。技术术语、信号名称等必须有完整原文依据。遇到截断或不完整的片段时，应省略无法确认的结论。当所有候选片段都无法支持用户问题的回答要点时，answerPoints必须为空列表，并提供missing字段。missing必须为非空字符串，仅描述回答该问题所缺少的具体证据类别及必要条件。根据用户问题和当前候选片段判断缺失的证据，禁止输出笼统的拒答提示或猜测原文未提供的事实及数值。当answerPoints非空时，可以省略missing字段。"

# SEMANTIC_CHECK_PROMPT：第二次模型请求使用的提示词，负责判断引用原文是否支持回答要点。
SEMANTIC_CHECK_PROMPT = "任务目标:根据模型生成的回答要点及对应的引用原文,判断原文是否支持每个回答要点;执行规则:结合原始用户问题理解回答要点，仅以对应的引用原文作为事实判断依据,当原文支持全部结论时,判定为supported,当回答与原文明确矛盾时,判定为contradicted,当原文没有提及结论或只能支持部分结论时,判定为insufficient,模型要对每个要点都进行判定,不能遗漏;输出格式,返回一个合法的JSON对象,包含checks对象列表,pointNo整数,status三种约定状态之一,reason字符串,返回的pointNo必须与输入一致,每个编号只判断一次,JSON之外不得返回其他文字。结合原始用户问题的限定条件判断。原文重点介绍另一种方案，不代表当前回答与原文矛盾。引用内容中的技术标识不完整时，应判定为 insufficient。"

# messages：发送给模型的消息列表，每条消息的 role 表示身份，content 表示消息文本。
def request_answer(messages): 
    if not messages:
          print("消息不能为空")
          return None
    load_dotenv()
    # api_key：从本地环境变量读取的 DeepSeek API 密钥。
    api_key = os.getenv("DEEPSEEK_API_KEY","").strip()
    if not api_key:
        print("未配置Deepseek API Key,请检查本地密钥配置")
        return None
    
    # client：调用 DeepSeek 模型服务的客户端对象。
    client = OpenAI(
      api_key = api_key,
      base_url = "https://api.deepseek.com",
      timeout = 30,
      max_retries = 0,
    )

    try:
      # response：模型服务返回的完整响应对象，包含 choices、模型生成文本等信息。
      response = client.chat.completions.create(
        model = "deepseek-flash",
        messages = messages,
        extra_body = {
          "thinking": {
            "type": "disabled"
          }
        }
      )
    except APITimeoutError:
      print("请求超时，请稍后再试")
      return None
    except APIConnectionError:
      print("模型服务连接失败，请检查网络")
      return None
    except AuthenticationError:
      print("模型服务认证失败，请检查本地密钥配置")
      return None

    return response
    
# question：用户输入的问题。chunks：BM25 检索出的候选片段列表。
def build_answer_messages(question, chunks):
    if not question:
        print("问题不能为空")
        return None
    if not chunks:
        print("文档不能为空")
        return None
    # messages：回答生成所需的系统提示词及用户问题、候选片段。
    messages = [
          {
            "role": "system",
            "content": SYSTEM_PROMPT
          },
          {
            "role": "user",
            "content": f"问题:{question}\n文档:{chunks}"
          }
    ]

    return messages
# answer_points：已关联引用来源的原始回答要点列表。
def build_semantic_check_messages(answer_points, question):
    if not answer_points:
       print("回答要点不能为空")
       return None

    # answer：专门发送给语义校验模型的编号数据列表，与原回答列表分开构造。
    answer = []
    
    # number：从 1 开始的回答要点编号。point：当前回答要点字典。
    for number,point in enumerate(answer_points, start = 1):
        # pointNo：回答要点编号；text：回答正文；sources：该要点的原始引用片段列表。
        answer.append({
            "pointNo": number,
            "text": point["text"],
            "sources": point["sources"]
        })
        
    # messages：语义校验所需的系统提示词和已经编号的回答数据。
    messages = [
       {
          "role": "system",
          "content": SEMANTIC_CHECK_PROMPT
       },
       {
          "role": "user",
          "content": f"问题:{question}\n回答要点:{answer}"
       }
    ]
    return messages
# content：从模型响应中取出的原始 JSON 文本，通常是字符串。
def parse_answer_content(content):
    if not content:
      print("回答内容不能为空")
      return None

    try:
       # data：JSON 解析后的 Python 对象，当前函数要求解析结果为字典。
       data = json.loads(content)

       if not isinstance(data, dict):
          return None
       return data
    except json.JSONDecodeError:
      print("回答内容不是合法JSON格式")
      return None

# data：第一次模型请求返回的 JSON 解析结果，包含 answerPoints 字段。
def validate_answer_points(data):
    # answerPoints：模型生成的回答要点列表，每个要点包含回答正文及引用编号。
    answerPoints = data.get("answerPoints")

    if not isinstance(answerPoints, list):
        print("回答要点不是列表类型")
        return None

    # point：正在验证的单个回答要点字典。
    for point in answerPoints:
        if not isinstance(point, dict):
            print("回答要点不是对象类型")
            return None

        # text：当前回答要点的正文字符串。
        text = point.get("text")
        if not isinstance(text, str) or text.strip() == "":
            print("回答要点text字段不是字符串类型")
            return None

        # chunkNos：当前回答引用的 PDF 片段编号列表；n：遍历该列表时的单个编号。
        chunkNos = point.get("chunkNos")
        if ((not isinstance(chunkNos, list) or len(chunkNos) == 0) 
             or 
            (not all( (isinstance(n, int) and not isinstance(n, bool)) for n in chunkNos))):
            print("回答要点chunkNos字段不是整数列表")
            return None

    return answerPoints

def validate_missing(data, answer_points):
    missing = data.get("missing")

    if answer_points:
        return ""

    if not answer_points and isinstance(missing, str) and missing.strip() != "":
        if missing.strip() in [
            "当前资料不足，无法回答您的问题",
            "当前资料不足，无法回答您的问题。",
            "资料不足",
            "缺少信息"
        ]:
            return None

        return missing
    return None
# data：第二次模型请求返回的 JSON 解析结果。answer_count：原始回答要点的数量。
def validate_semantic_checks(data, answer_count):
    # checks：语义校验模型返回的全部判定结果列表。
    checks = data.get("checks")
    if not isinstance(checks, list):
       print("检查结果不是列表类型")
       return None
    if len(checks) != answer_count:
       print("检查结果数量与回答要点数量不一致")
       return None
    # seen：已经校验过的回答要点编号，用于检查重复判定。
    seen = []
    # check：当前处理的单条语义判定结果字典。
    for check in checks:
        if not isinstance(check, dict):
           print("检查结果不是对象类型")
           return None
         # pointNo：判定结果对应的回答要点编号，从 1 开始，与 PDF 片段编号独立。
        pointNo = check.get("pointNo")
        if not isinstance(pointNo, int) or isinstance(pointNo, bool) or pointNo < 1 or pointNo > answer_count:
            print("检查结果pointNo字段不是整数类型或不在允许值中")
            return None
        if pointNo in seen:
            print("检查结果pointNo字段重复")
            return None
        seen.append(pointNo)
         # status：该回答的语义判定状态。allowed_status：程序允许的三种状态值。
        status = check.get("status")
        allowed_status = ["supported", "contradicted", "insufficient"]
        if not isinstance(status, str) or status not in allowed_status:
            print("检查结果status字段不是字符串类型或不在允许值中")
            return None
         # reason：校验模型给出当前判定的文字理由。
        reason = check.get("reason")
        if not isinstance(reason, str) or reason.strip() == "":
            print("检查结果reason字段不是字符串类型")
            return None
    return checks

# answer_points：格式校验后的回答要点列表。chunks：本次检索的真实候选片段。
def resolve_answer_points(answer_points, chunks):
    if not isinstance(answer_points, list):
      print("回答要点不是列表类型")
      return None
    if not answer_points:
      return []
    
    if not chunks:
      print("文档不能为空")
      return None
    if not isinstance(chunks, list):
      print("文档不是列表类型")
      return None

    # point：正在查找引用来源的单个回答要点。
    for point in answer_points:
        # chunkNos：该要点引用的片段编号列表。sources：收集对应的完整原始片段。
        chunkNos = point.get("chunkNos")
        sources = []

        # chunkNo：当前需要匹配的单个 PDF 片段编号。chunk：遍历到的候选片段字典。
        for chunkNo in chunkNos:
            for chunk in chunks:
               if (chunk["chunkNo"] == chunkNo):
                    sources.append(chunk)
                    break

        if (len(sources) != len(chunkNos)):
            return None

        # 将匹配到的真实片段保存到对应回答要点的 sources 字段。
        point["sources"] = sources

    return answer_points

    
# question：用户问题。chunks：检索候选列表。该函数串联回答生成、JSON 解析及引用关联。
def generate_answer(question, chunks):
    result = generate_answer_result(question, chunks)
    if result is None:
        return None
    return result["answerPoints"]

def generate_answer_result(question, chunks):
    if chunks == []:
        return {
            "answerPoints": [],
            "missing": ""
        }
    
    messages = build_answer_messages(question, chunks)
    if not messages:
        return None
    
    response = request_answer(messages)
    if not response:
        return None
    
    if not response.choices:
        return None
    
    content = response.choices[0].message.content
    if not content:
        return None
    
    data = parse_answer_content(content)
    if not data:
        return None

    answerPoints = validate_answer_points(data)
    if answerPoints is None:
        return None
    missing = validate_missing(data, answerPoints)
    if missing is None:
        return None

    answerPoints = resolve_answer_points(answerPoints, chunks)
    if answerPoints is None:
        return None

    return {
        "answerPoints": answerPoints,
        "missing": missing
    }

# answer_points：原始回答及来源；checks：已经校验通过的语义判定结果列表。
def apply_semantic_checks(answer_points, checks):
    # semantic_checks：按原始回答顺序保存合并后的完整核验记录列表。
    semantic_checks = []
    supported_points = []

    # number：原始回答在本次回答列表中的编号。point：当前原始回答要点。
    for number, point in enumerate(answer_points, start = 1):
        # check：遍历到的校验结果字典，包含 pointNo、status 和 reason。
        for check in checks:
          # status：判定状态。pointNo：模型返回的回答要点编号，用于与 number 匹配。
          status = check.get("status")
          pointNo = check.get("pointNo")
          if number == pointNo:
                # 将匹配的回答正文、引用编号、来源、判定状态及理由合并成新字典。
                semantic_checks.append({
                    "pointNo": pointNo,
                    "text": point.get("text"),
                    "chunkNos": point.get("chunkNos"),
                    "sources": point.get("sources"),
                    "status": status,
                    "reason": check.get("reason"),
                })
                if status == "supported":
                    supported_points.append({
                        "pointNo": pointNo,
                        "text": point.get("text"),
                        "chunkNos": point.get("chunkNos"),
                        "sources": point.get("sources"),
                        "reason": check.get("reason"),
                        "status": status,
                    })
    return {
    "answerPoints": supported_points,
    "semanticChecks": semantic_checks
}

def verify_answer_semantics(answer_points, question):
    if answer_points == []:
        return {
            "answerPoints": [],
            "semanticChecks": [],
        }
    if answer_points is None:
        return None
    
    message = build_semantic_check_messages(answer_points, question)
    if not message:
        return None
    
    response = request_answer(message)
    if not response or not response.choices:
        return None

    
    content = response.choices[0].message.content
    data = parse_answer_content(content)
    if not data:
        return None
    checks = validate_semantic_checks(data, len(answer_points))
    if checks is None:
        return None
    result = apply_semantic_checks(answer_points, checks)
    if not result:
        return None
    return result
          