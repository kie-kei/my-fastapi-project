# FastAPI: ToDo и Short URL

Два сервиса на FastAPI с SQLite и Docker.

- `todo_app/` (порт 8000): CRUD задач, БД в `data/todo.db`.
- `shorturl_app/` (порт 8001): сокращение ссылок, БД в `data/shorturl.db`.

Таблицы создаются при старте. В контейнере базы лежат в `/app/data` (путь задаётся через `DB_PATH`). Документация на `/docs`.

## Локальный запуск

```bash
# ToDo
cd todo_app && pip install -r requirements.txt && uvicorn main:app --port 8000

# Short URL
cd shorturl_app && pip install -r requirements.txt && uvicorn main:app --port 8001
```

## Docker

Создание томов:

```bash
docker volume create todo_data
docker volume create shorturl_data
```

Сборка:

```bash
docker build -t todo-service:latest todo_app/
docker build -t shorturl-service:latest shorturl_app/
```

Запуск:

```bash
docker run -d --name todo-app -p 8000:80 -v todo_data:/app/data todo-service:latest
docker run -d --name shorturl-app -p 8001:80 -v shorturl_data:/app/data shorturl-service:latest
```

Запуск из Docker Hub:

```bash
docker run -d -p 8000:80 -v todo_data:/app/data kieq/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data kieq/shorturl-service:latest
```

## Проверка

```bash
curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d '{"title":"Задача 1"}'
curl http://localhost:8000/items
curl -X POST http://localhost:8001/shorten -H "Content-Type: application/json" -d '{"url":"https://netology.ru/"}'
curl -i http://localhost:8001/<short_id>
curl http://localhost:8001/stats/<short_id>
```
