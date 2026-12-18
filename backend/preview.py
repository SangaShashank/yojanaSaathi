"""Local, disposable preview. Run as a separate process with python -m backend.preview."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def prepare_preview(folder: Path):
    # Set process-only overrides before any application imports or dotenv loading.
    path = folder / "preview.sqlite"
    os.environ["DATABASE_URL"] = f"sqlite:///{path.as_posix()}"
    os.environ["YOJANA_STORAGE"] = str(folder / "files")

    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.ext.compiler import compiles
    from sqlalchemy import event
    from datetime import datetime, timedelta, timezone
    from time import perf_counter_ns
    from backend.app.db.base import Base
    from backend.app.db.models import Application, HumanConfirmation, SchemeEvaluation
    from backend.app.db.session import engine

    if engine.name != "sqlite" or Path(engine.url.database) != path or path.exists():
        raise RuntimeError("Preview requires a new temporary store in a fresh process.")

    @compiles(JSONB, "sqlite")
    def sqlite_json(column, compiler, **kwargs):
        return "JSON"

    for index in HumanConfirmation.__table__.indexes:
        if index.name == "uq_human_confirmations_pending_case":
            index.dialect_options["sqlite"]["where"] = index.dialect_options["postgresql"]["where"]

    # SQLite's clock rounds inserts to seconds, and Windows wall time can
    # repeat between inserts. Preserve creation order for rapid selections.
    origin, start = datetime.now(timezone.utc), perf_counter_ns()

    def timestamp():
        return origin + timedelta(microseconds=(perf_counter_ns() - start) // 1000)

    @event.listens_for(Application, "before_insert")
    def stamp_application(mapper, connection, target):
        if target.created_at is None:
            target.created_at = timestamp()

    @event.listens_for(SchemeEvaluation, "before_insert")
    def stamp_evaluation(mapper, connection, target):
        if target.evaluated_at is None:
            target.evaluated_at = timestamp()

    Base.metadata.create_all(engine)
    from backend.scripts.seed import seed_schemes
    seed_schemes(verbose=False)
    return engine


if __name__ == "__main__":
    import argparse
    import uvicorn

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--test", action="store_true", help="Run the offline suite in the temporary preview")
    args = parser.parse_args()
    if args.test:
        os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY"):
            os.environ[key] = ""
    with TemporaryDirectory(prefix="yojana-preview-") as directory:
        engine = prepare_preview(Path(directory))
        try:
            if args.test:
                import pytest
                raise SystemExit(pytest.main([
                    "-q", "-p", "no:cacheprovider", "--ignore=backend/tests/test_database_integration.py",
                    "backend/tests",
                ]))
            uvicorn.run("backend.app.main:app", host="127.0.0.1", port=args.port)
        finally:
            engine.dispose()
