import subprocess
import sys

import pytest

from movienight import __version__, cli, main


def test_version_flag_works_without_env(tmp_path) -> None:
    # Must succeed even in an empty directory with no .env / SECRET_KEY.
    result = subprocess.run(
        [sys.executable, "-m", "movienight.cli", "--version"],
        cwd=tmp_path,
        env={"PATH": ""},
        capture_output=True,
        text=True,
        check=True,
    )
    assert f"movienight {__version__}" in result.stdout


def test_bundled_frontend_exists() -> None:
    assert (main.FRONTEND_DIR / "index.html").is_file()
    assert (main.FRONTEND_DIR / "app.html").is_file()
    assert (main.FRONTEND_DIR / "fonts" / "OFL.txt").is_file()


def test_serve_command_forwards_uvicorn_args(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_run(**kwargs: object) -> None:
        captured.update(kwargs)

    monkeypatch.setattr(cli, "_run_uvicorn", fake_run)
    rc = cli.main(["serve", "--host", "0.0.0.0", "--port", "9000", "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1"])
    assert rc == 0
    assert captured == {
        "host": "0.0.0.0",
        "port": 9000,
        "reload": False,
        "proxy_headers": True,
        "forwarded_allow_ips": "127.0.0.1",
    }


def test_seed_demo_command_populates_db() -> None:
    from movienight.database import SessionLocal
    from movienight.models import Movie, Round, User

    rc = cli.main(["seed-demo"])
    assert rc == 0
    with SessionLocal() as db:
        assert db.query(User).filter(User.username == "demo_admin").count() == 1
        assert db.query(Round).count() == 1
        assert db.query(Movie).count() == 5
