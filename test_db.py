from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from models import AnalysisHistory, Base


def test_history_crud_in_memory():
    engine = create_engine("sqlite:///:memory:")

    try:
        Base.metadata.create_all(engine)

        with Session(engine) as db:
            history = AnalysisHistory(
                position="数据库 CRUD 验收",
                user_skills="Python",
                required_skills="Python,FastAPI",
                rate=0.5,
                source="manual",
            )
            db.add(history)
            db.flush()
            record_id = history.id
            assert record_id is not None
            db.commit()

        with Session(engine) as db:
            history = db.get(AnalysisHistory, record_id)
            assert history is not None
            assert history.rate == 0.5

            history.user_skills = "Python,FastAPI"
            history.rate = 1.0
            db.commit()

        with Session(engine) as db:
            history = db.get(AnalysisHistory, record_id)
            assert history is not None
            assert history.user_skills == "Python,FastAPI"
            assert history.rate == 1.0

            db.delete(history)
            db.commit()

        with Session(engine) as db:
            assert db.get(AnalysisHistory, record_id) is None

        print(f"SQLite 内存库 CRUD 验收通过，临时记录编号：{record_id}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    test_history_crud_in_memory()