from fastapi import FastAPI, UploadFile, File, HTTPException
from typing import List
import json
import os
import warnings

from app.schemas import (
    RecognizeResponse,
    SearchRequest,
    RecipeShort,
    RecipeDetail,
    IngredientDetail
)
from recipe_selector import RecipeSelector, UnknownExcludedProducts

app = FastAPI(
    title="AI Recipe Assistant API",
    description="Серверная часть для проекта по распознаванию продуктов",
    version="0.3.0"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RECIPES_PATH = os.path.join(BASE_DIR, "recipes.json")
PRODUCTS_PATH = os.path.join(BASE_DIR, "products.json")

with open(RECIPES_PATH, "r", encoding="utf-8-sig") as f:
    RECIPES_DB = json.load(f)

with open(PRODUCTS_PATH, "r", encoding="utf-8-sig") as f:
    PRODUCTS_DB = json.load(f)["products"]

PRODUCTS = {p["product_id"]: p for p in PRODUCTS_DB}
RECIPE_BY_ID = {r["recipe_id"]: r for r in RECIPES_DB["recipes"]}
INGREDIENTS_BY_RECIPE = {}
for i in RECIPES_DB["recipe_ingredients"]:
    INGREDIENTS_BY_RECIPE.setdefault(i["recipe_id"], []).append(i)

SELECTOR = RecipeSelector(RECIPES_DB, PRODUCTS_DB)


@app.get("/api/v1/ping", tags=["System"])
async def ping():
    return {"status": "success", "message": "Сервер AI Recipe Assistant работает!"}


# --- BE-04 ---
@app.post("/api/v1/recognize", response_model=RecognizeResponse, tags=["ML"])
async def recognize(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Некорректный файл: требуется изображение (jpeg, png и т.д.)"
        )

    contents = await file.read()
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Файл пустой")

    # Заглушка вместо ML-модели Сани (ID из нового справочника)
    return RecognizeResponse(products=["P01", "P02", "P03"])


# --- BE-05 / BE-07: поиск рецептов через модуль Вари ---
@app.post("/api/v1/recipes/search", response_model=List[RecipeShort], tags=["Recipes"])
async def search_recipes(req: SearchRequest):
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            rows = SELECTOR.search(
                req.available_products,
                req.excluded_products,
                req.purchase_limit
            )
    except UnknownExcludedProducts as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Уточните исключённые продукты: {', '.join(exc.names)}"
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    # Если Варя вернула предупреждение о неизвестных имеющихся продуктах,
    # мы можем вернуть его в заголовке или просто не падать (подбор продолжается)
    # Для простоты оставляем 200.

    results = []
    for row in rows:
        missing_names = [
            PRODUCTS[pid]["name"] for pid in row["missing_required_ingredients"]
        ]
        results.append(
            RecipeShort(
                recipe_id=row["recipe_id"],
                name=RECIPE_BY_ID[row["recipe_id"]]["name"],
                match_percentage=row["match_percent"],
                missing_products=missing_names
            )
        )
    return results


# --- BE-05 / BE-07: карточка рецепта из полного каталога Вари ---
@app.get("/api/v1/recipes/{recipe_id}", response_model=RecipeDetail, tags=["Recipes"])
async def get_recipe(recipe_id: str):
    recipe = RECIPE_BY_ID.get(recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Рецепт не найден")

    ingredients_detail = []
    for ing in INGREDIENTS_BY_RECIPE.get(recipe_id, []):
        p = PRODUCTS[ing["product_id"]]
        ingredients_detail.append(
            IngredientDetail(
                product_id=p["product_id"],
                name=p["name"],
                required=ing["required"]
            )
        )

    return RecipeDetail(
        recipe_id=recipe["recipe_id"],
        name=recipe["name"],
        cooking_time=recipe["cooking_time"],
        instructions=recipe["instructions"],
        ingredients=ingredients_detail
    )