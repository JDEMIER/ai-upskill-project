#!/usr/bin/env python3
"""Verify the local development environment for this project."""

from __future__ import annotations

import argparse
import importlib
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

REQUIRED_PYTHON = (3, 11)
GEMINI_MODEL = "gemini-3.5-flash"
REQUIRED_PACKAGES = [
    "aiohttp",
    "feedparser",
    "mcp",
    "dotenv",
    "google.genai",
    "aiosqlite",
    "pytest",
    "ruff",
]


def fail(message: str, fix: str = "") -> None:
    """Print an actionable error and stop verification."""
    print(f"✗ {message}")
    if fix:
        print(f"  → {fix}")
    sys.exit(1)


def check_python_version() -> None:
    """Confirm Python 3.11 or newer."""
    if sys.version_info < REQUIRED_PYTHON:
        fail(
            f"Python version: {sys.version.split()[0]} (need ≥ 3.11)",
            "Install Python 3.11+ and recreate the virtual environment.",
        )
    print(f"✅ Python version: {sys.version.split()[0]}")


def check_venv() -> None:
    """Confirm that a virtual environment is active."""
    if sys.prefix == sys.base_prefix:
        fail(
            "Virtual environment: not active",
            "Activate .venv before running this script.",
        )
    print("✅ Virtual environment: Active")


def check_dependencies() -> None:
    """Confirm required packages can be imported."""
    missing = []

    for package in REQUIRED_PACKAGES:
        try:
            importlib.import_module(package)
        except ImportError:
            missing.append(package)

    if missing:
        fail(
            f"Dependencies: missing {', '.join(missing)}",
            "Run `pip install -r requirements.txt`.",
        )

    print("✅ Dependencies: All installed")


def check_env() -> str:
    """Confirm a Gemini API key is available without displaying it."""
    from dotenv import load_dotenv

    env_path = Path(".env")

    if not env_path.exists():
        fail(
            ".env file: not found",
            "Create .env in the repository root and add GEMINI_API_KEY.",
        )

    load_dotenv(env_path)
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        fail(
            "GEMINI_API_KEY: not set",
            "Add `GEMINI_API_KEY=your_key_here` to .env.",
        )

    print("✅ API key: Configured")
    return api_key


def check_project_structure() -> None:
    """Confirm expected project files and directories exist."""
    required_paths = [
        "src",
        "tests",
        "docs",
        "data",
        "requirements.txt",
        ".env.example",
    ]
    missing = [path for path in required_paths if not Path(path).exists()]

    if missing:
        fail(
            f"Project structure: missing {', '.join(missing)}",
            "Run this script from the repository root.",
        )

    print("✅ Project structure: Valid")


def check_imports() -> None:
    """Confirm the project package is importable."""
    try:
        import src  # noqa: F401
    except Exception as exc:
        fail(
            f"Import paths: cannot import src ({exc})",
            "Confirm the virtual environment is active and dependencies exist.",
        )

    print("✅ Import paths: Working")


def check_gemini_connection(api_key: str) -> None:
    """Make one live Gemini request when explicitly requested."""
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents="Reply with exactly: Gemini connection successful.",
        )
        text = (response.text or "").strip()

        if not text:
            fail(
                "Gemini connection: empty response",
                "Check provider status, quota, and API-key permissions.",
            )
    except Exception as exc:
        fail(
            f"Gemini connection: {exc}",
            "Check Gemini quota, provider availability, and GEMINI_API_KEY.",
        )

    print(f"✅ Gemini ({GEMINI_MODEL}): Working")


def main() -> None:
    """Run local checks and optionally verify a live Gemini request."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check-gemini",
        action="store_true",
        help="Make one live request to Gemini.",
    )
    args = parser.parse_args()

    print("🔍 Verifying AI Upskill Project setup...\n")

    check_python_version()
    check_venv()
    check_dependencies()
    api_key = check_env()
    check_project_structure()
    check_imports()

    if args.check_gemini:
        check_gemini_connection(api_key)
    else:
        print(
            "ℹ️ Gemini API call skipped. Run "
            "`python scripts/verify_setup.py --check-gemini` "
            "when quota is available."
        )

    print("\n🎉 Setup verification complete!")


if __name__ == "__main__":
    main()
