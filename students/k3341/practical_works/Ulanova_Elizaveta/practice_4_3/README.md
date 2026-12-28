# Практика 4.3. CORS

Я подключила `django-cors-headers` к серверу ЛР3, разместила `CorsMiddleware` перед `CommonMiddleware` и разрешила origin клиентского приложения на портах 5173 и 5183 для `127.0.0.1` и `localhost`. Для учебного API воинов отдельно разрешены соответствующие origin практики 4.2 на портах 5174 и 5184. Токенная авторизация Djoser передаётся в заголовке `Authorization`.

Предварительный запрос OPTIONS проверяет заголовки `Access-Control-Allow-Origin`, `Access-Control-Allow-Methods` и `Access-Control-Allow-Headers`. Для других origin CORS-заголовок разрешения не выдаётся.
