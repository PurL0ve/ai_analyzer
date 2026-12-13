import os
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

os.environ["DATABASE_URL"] = "sqlite://"

import main
from models import Base

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
Base.metadata.create_all(engine)

JD = "必需：Python。加分：Redis。"


def get_test_db():
    with Session(engine) as db:
        yield db


def history_count(client):
    response = client.get("/history")
    response.raise_for_status()
    return len(response.json()["data"])


def fixed_sections(required):
    return {
        "responsibilities": [],
        "required_skills": required,
        "preferred_skills": ["Redis"],
    }


def run_case(client, name, sections, skills, status, expected_delta):
    before = history_count(client)

    with patch.object(
        main.jd_extractor, "extract_jd_sections", return_value=sections
    ) as extract:
        response = client.post(
            "/analyze-jd",
            json={"position": "后端开发", "jd": JD, "user_skills": skills},
        )
        extract.assert_called_once_with(JD)

    body = response.json()
    delta = history_count(client) - before
    print(f"{name} | HTTP {response.status_code} | 历史新增 {delta} 条 | {body}")

    assert response.status_code == status, (name, body)
    assert delta == expected_delta, (name, delta)
    return body


if __name__ == "__main__":
    main.app.dependency_overrides[main.get_db] = get_test_db
    try:
        with (
            patch.object(
                main.jd_extractor,
                "OpenAI",
                side_effect=AssertionError("验收中意外进入真实模型调用"),
            ),
            TestClient(main.app) as client,
        ):
            failure = run_case(client, "提取失败", None, ["Python"], 502, 0)
            assert failure["detail"] == "JD技能提取失败"

            empty = run_case(client, "只有加分项", fixed_sections([]), ["Python"], 400, 0)
            assert empty["detail"] == "未提取到技能，请手填岗位要求后点『开始分析』"

            zero = run_case(client, "有效要求零匹配", fixed_sections(["Python"]), ["Go"], 200, 1)
            assert zero["data"]["rate"] == 0.0
            assert zero["data"]["missing"] == ["python"]

            full = run_case(
                client, "重复必需项与加分项",
                fixed_sections(["Python", "python"]), ["Python"], 200, 1,
            )
            assert full["data"]["rate"] == 1.0
            assert full["data"]["required_skills"] == ["python"]
            assert full["data"]["missing"] == []

        print("四组验收均通过")
    finally:
        main.app.dependency_overrides.pop(main.get_db, None)
        engine.dispose()