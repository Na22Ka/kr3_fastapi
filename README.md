Запуск заданий

6.1     uvicorn task_6_1.app:app --reload --port 8001

curl -u admin:secret123 http://localhost:8001/login
# Ответ: {"message":"You got my secret, welcome"}



6.2 uvicorn task_6_2.app:app --reload --port 8002

# Регистрация
curl -X POST -H "Content-Type: application/json" \
-d '{"username": "user1", "password": "correctpass"}' \
http://localhost:8002/register
# Логин
curl -u user1:correctpass http://localhost:8002/login



6.3 uvicorn task_6_3.app:app --reload --port 8003

# DEV режим — доступ к /docs с аутентификацией
curl -u docsadmin:docspass http://localhost:8003/docs

# PROD режим
# Linux/Mac: MODE=PROD uvicorn task_6_3.app:app --reload --port 8003
# Windows cmd: set MODE=PROD && uvicorn task_6_3.app:app --reload --port 8003
# Windows PowerShell: $env:MODE="PROD"; uvicorn task_6_3.app:app --reload --port 8003

# В PROD режиме /docs вернет 404
curl http://localhost:8003/docs



6.4 uvicorn task_6_4.app:app --reload --port 8004

# Логин (успех определяется случайно)
curl -X POST -H "Content-Type: application/json" \
-d '{"username": "john_doe", "password": "securepassword123"}' \
http://localhost:8004/login

# Защищенный ресурс
curl -H "Authorization: Bearer <токен>" http://localhost:8004/protected_resource



6.5 uvicorn task_6_5.app:app --reload --port 8005

# Регистрация (1 запрос в минуту)
curl -X POST -H "Content-Type: application/json" \
-d '{"username": "alice", "password": "qwerty123"}' \
http://localhost:8005/register

# Логин (5 запросов в минуту)
curl -X POST -H "Content-Type: application/json" \
-d '{"username": "alice", "password": "qwerty123"}' \
http://localhost:8005/login

# Защищенный ресурс
curl -H "Authorization: Bearer <токен>" http://localhost:8005/protected_resource


7.1 uvicorn task_7_1.app:app --reload --port 8007

# Регистрация админа
curl -X POST -H "Content-Type: application/json" \
-d '{"username": "admin1", "password": "admin123", "role": "admin"}' \
http://localhost:8007/register

# Регистрация пользователя
curl -X POST -H "Content-Type: application/json" \
-d '{"username": "user1", "password": "user123", "role": "user"}' \
http://localhost:8007/register

# Логин
curl -X POST -H "Content-Type: application/json" \
-d '{"username": "admin1", "password": "admin123"}' \
http://localhost:8007/login

# Чтение (всем)
curl -H "Authorization: Bearer <токен>" http://localhost:8007/protected_resource

# Создание (только admin)
curl -X POST -H "Authorization: Bearer <токен>" http://localhost:8007/resource

# Обновление (admin и user)
curl -X PUT -H "Authorization: Bearer <токен>" http://localhost:8007/resource/1

# Удаление (только admin)
curl -X DELETE -H "Authorization: Bearer <токен>" http://localhost:8007/resource/1


8.1 cd task_8_1 && uvicorn main:app --reload --port 8008

curl -X POST -H "Content-Type: application/json" \
-d '{"username": "test_user", "password": "12345"}' \
http://localhost:8008/register
# Ответ: {"message":"User registered successfully!"}


8.2 cd task_8_2 && uvicorn main:app --reload --port 8009

# Создание
curl -X POST -H "Content-Type: application/json" \
-d '{"title": "Buy groceries", "description": "Milk, eggs, bread"}' \
http://localhost:8009/todos

# Получение
curl http://localhost:8009/todos/1

# Обновление
curl -X PUT -H "Content-Type: application/json" \
-d '{"completed": true}' \
http://localhost:8009/todos/1

# Удаление
curl -X DELETE http://localhost:8009/todos/1