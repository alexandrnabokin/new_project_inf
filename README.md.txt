# AI Recipe Assistant — Backend

Сервер на FastAPI: принимает фото, возвращает продукты, подбирает рецепты с исключениями и лимитом, отдаёт карточку.

## Запуск
1. Открыть терминал в папке `BE-02_backend`.
2. `python -m pip install -r requirements.txt`
3. `python -m uvicorn main:app --reload`
4. Открыть `http://127.0.0.1:8000/docs`

Если порт занят: добавить `--port 8001` и открыть `http://127.0.0.1:8001/docs`.
Если `python` не распознаётся — попробовать `python3` или `py`.

## Проверка в Swagger
* `POST /api/v1/recognize` → Try it out → картинка → Execute → 200 и список ID. `.txt` → 400.
* `POST /api/v1/recipes/search` → Try it out → вставить:
  ```json
  {"available_products": ["P01","P02","P03","P04"], "excluded_products": [], "purchase_limit": 0}
→ Execute → R01, R02.

С excluded_products: ["P02"], purchase_limit: 3 → R02, R04, R09, R03, R06, R07.

GET /api/v1/recipes/R02 → карточка; UNKNOWN → 404.