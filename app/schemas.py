from pydantic import BaseModel
from typing import List, Optional, Union

class RecognizeResponse(BaseModel):
    products: List[str]

class SearchRequest(BaseModel):
    available_products: List[str]
    excluded_products: List[str] = []
    # 0, 1, 2, 3 или "unlimited"
    purchase_limit: Union[int, str] = "unlimited"

class RecipeShort(BaseModel):
    recipe_id: str
    name: str
    match_percentage: float
    missing_products: List[str]

class IngredientDetail(BaseModel):
    product_id: str
    name: str
    required: bool

class RecipeDetail(BaseModel):
    recipe_id: str
    name: str
    cooking_time: int
    instructions: List[str]
    ingredients: List[IngredientDetail]