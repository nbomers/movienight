"""Command-line interface for running and demoing movienight."""

from __future__ import annotations

import argparse
import os
import secrets
import tempfile
from collections.abc import Sequence

from movienight import __version__


def _add_server_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Reload on code changes (development only)")
    parser.add_argument(
        "--proxy-headers",
        action="store_true",
        help="Trust X-Forwarded-For / X-Forwarded-Proto from a reverse proxy",
    )
    parser.add_argument(
        "--forwarded-allow-ips",
        default=None,
        help="Comma-separated proxy IPs allowed with --proxy-headers (default: uvicorn / FORWARDED_ALLOW_IPS)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="movienight",
        description="Self-hosted movie-night voting app for friend groups.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command")

    serve_parser = subparsers.add_parser("serve", help="Run the movienight web server (default)")
    _add_server_args(serve_parser)

    demo_parser = subparsers.add_parser(
        "demo",
        help="Start a temporary demo instance with sample users and films (no .env required)",
    )
    demo_parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    demo_parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")

    subparsers.add_parser("seed-demo", help="Seed the configured database with demo users and films")

    return parser


def _run_uvicorn(
    *,
    host: str,
    port: int,
    reload: bool = False,
    proxy_headers: bool = False,
    forwarded_allow_ips: str | None = None,
) -> None:
    import uvicorn

    kwargs: dict[str, object] = {
        "host": host,
        "port": port,
        "reload": reload,
        "proxy_headers": proxy_headers,
    }
    if forwarded_allow_ips is not None:
        kwargs["forwarded_allow_ips"] = forwarded_allow_ips
    uvicorn.run("movienight.main:app", **kwargs)  # type: ignore[arg-type]


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command or "serve"

    if command == "seed-demo":
        from movienight.seed_demo import main as seed_main

        seed_main()
        return 0

    if command == "demo":
        with tempfile.TemporaryDirectory(prefix="movienight-demo-") as tmpdir:
            db_path = os.path.join(tmpdir, "demo.db")
            os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
            os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(48))

            from movienight.seed_demo import DEMO_PASSWORD, main as seed_main

            seed_main()
            print(f"Starting temporary demo at http://{args.host}:{args.port}")
            print(f"Users: demo_admin, alex, sam, robin (password: {DEMO_PASSWORD})")
            _run_uvicorn(host=args.host, port=args.port)
        return 0

    # Default: serve
    _run_uvicorn(
        host=getattr(args, "host", "127.0.0.1"),
        port=getattr(args, "port", 8000),
        reload=getattr(args, "reload", False),
        proxy_headers=getattr(args, "proxy_headers", False),
        forwarded_allow_ips=getattr(args, "forwarded_allow_ips", None),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
