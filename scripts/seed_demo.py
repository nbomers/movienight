"""Compatibility shim — use `movienight seed-demo` instead."""

from movienight.seed_demo import DEMO_PASSWORD, MOVIES, main

__all__ = ["DEMO_PASSWORD", "MOVIES", "main"]

if __name__ == "__main__":
    main()
