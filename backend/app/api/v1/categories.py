import json
from pathlib import Path

from fastapi import APIRouter

router = APIRouter()

_CATEGORIES_PATH = Path(__file__).resolve().parents[2] / "data" / "categories.json"


@router.get("/categories")
def list_categories() -> list[dict]:
    with _CATEGORIES_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)
