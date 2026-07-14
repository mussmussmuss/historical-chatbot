"""Vercel Python serverless entry — re-export FastAPI app."""
import sys
from pathlib import Path

# Ensure project root is on sys.path so `import app` works
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402
