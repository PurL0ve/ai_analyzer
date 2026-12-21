import json
import analyzer
import os
from dotenv import load_dotenv
from openai import (
    OpenAI,
    APITimeoutError,
    APIConnectionError,
    AuthenticationError,
)

def parse_jd_sections(content):
    if not isinstance(content,str):
      print("模型返回内容必须是字符串")
      return None
    try:
      data = json.loads(content)
      if isinstance(data, dict):
        responsibilities = data.get("responsibilities")
        required_skills = data.get("required_skills")
        preferred_skills = data.get("preferred_skills") 
      else: 
         print("返回的JSON必须是对象")
         return None
      if responsibilities is None or required_skills is None or preferred_skills is None:
         print("返回的JSON必须包含responsibilities、required_skills和preferred_skills字段")
         return None
      if isinstance(responsibilities,list) and isinstance(required_skills,list) and isinstance(preferred_skills,list):
        for item in responsibilities:
            if not isinstance(item,str):
                print("responsibilities字段必须是字符串列表")
                return None
            if item.strip() == "":
                print("responsibilities字段中的字符串不能为空")
                return None
        for skills in required_skills + preferred_skills:
            if not isinstance(skills,str):
                print("required_skills和preferred_skills字段必须是字符串列表")
                return None
            if skills.strip() == "":
                print("required_skills和preferred_skills字段中的字符串不能为空")
                return None
        return {
            "responsibilities": responsibilities,
            "required_skills": required_skills,
            "preferred_skills": preferred_skills
         }
      else:
        print("responsibilities、required_skills和preferred_skills字段必须是列表")
        return None
    except json.JSONDecodeError:
        print("返回格式不正确")
        return None

def analyze_jd_response(response, user_skills):
    sections = extract_jd_sections_from_response(response)
    if sections is not None:
      result = analyzer.analyze(
          user_skills=user_skills,
          required_skills=sections["required_skills"]
      )
      return {
          "sections": sections,
          "analysis": result
      }
    else:
      return None

def extract_jd_sections_from_response(response):
   content = response.choices[0].message.content
   return parse_jd_sections(content)

def extract_jd_sections(jd):
   if not jd.strip():
       print("JD不能为空")
       return None
   load_dotenv()
   api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
   if not api_key:
       print("未配置 DEEPSEEK_API_KEY，请检查本地密钥配置")
       return None

   client = OpenAI(
       api_key=api_key,
       base_url="https://api.deepseek.com",
       timeout = 30,
       max_retries = 0
   )
   messages = [
   {
        "role": "system",
        "content": "按 JD 原文提取职责、必需项和加分项，对应 responsibilities、`required_skills`、`preferred_skills`。三个值都用字符串列表，没有内容就用 []。正文只包含一个合法的 JSON 对象。"
    },
    {
        "role": "user",
        "content": jd
    }
   ]
   try:
       response = client.chat.completions.create(
        model = "deepseek-flash",
        messages = messages,
        extra_body = {"thinking":{"type":"disabled"}}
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
   return extract_jd_sections_from_response(response)
