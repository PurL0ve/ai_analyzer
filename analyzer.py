import re

def clean_skills(skills):
    cleaned = []

    for skill in skills:
        new_skill = skill.strip()
        new_skill = new_skill.lower()
        cleaned.append(new_skill)

    result = []

    for skill in cleaned:
        if skill not in result:
         if skill != "":
            result.append(skill)

    return result

def analyze(user_skills,required_skills):
  matched = []
  missing = []
  rate = 0
  user_skills = clean_skills(user_skills)
  required_skills = clean_skills(required_skills)

  matched_options = {}
  for skill in required_skills:
    hit_options = []
    is_match = False
    options = re.split(
      r"\s+或\s+|(?<=[A-Za-z0-9+#])\s*或\s*(?=[A-Za-z0-9.])",
      skill,
    )
    for option in options:
      option = option.strip()
      if option in user_skills:
        hit_options.append(option)
    is_match = bool(hit_options)
    if is_match:
      matched.append(skill)
      matched_options[skill] = hit_options
    else:
      missing.append(skill)
  if len(required_skills) > 0:
    rate = len(matched) / len(required_skills)
  else:
    rate = 0
  return {
    "matched": matched,
    "missing": missing,
    "rate": rate,
    "required_skills": required_skills,
    "matched_options": matched_options,
  }

