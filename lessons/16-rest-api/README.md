# Lesson 16 - REST API (Django REST Framework)

Шестнадцатый урок курса Django for Beginners. Вы продолжите проект из Lesson 15 и добавите магазину **API** - адреса, которые отдают данные не HTML-страницей, а в формате JSON.

**Главная тема урока:** REST API с помощью библиотеки Django REST Framework (DRF).

## Что нужно знать до урока

Модели (Lesson 05), `ModelForm` и валидацию (Lesson 07), authentication и `login_required` (Lesson 09), URL routing и `include()` (Lesson 02).

## Что не нужно запоминать

Все классы DRF и все HTTP-коды ответа. Достаточно понять цепочку: serializer превращает модель в JSON и проверяет входящие данные, view решает, что делать с запросом, router создаёт URL. Остальное можно подсмотреть в таблицах этого README или в документации DRF.

## Что изучается в этом уроке

- что такое API, REST и JSON;
- библиотека Django REST Framework и зачем она нужна;
- serializer (`ModelSerializer`);
- API view на функции: `@api_view` и `Response`;
- `ModelViewSet` - CRUD для модели в одном классе;
- router (`DefaultRouter`) - автоматические URL;
- permissions: `IsAuthenticatedOrReadOnly`;
- HTTP-методы и коды ответа: 200, 201, 204, 400, 403, 404, 405;
- browsable API - просмотр API в браузере.

## Цель урока

**Главное:** по адресу `/api/products/` программы могут получать список товаров в JSON, а вошедшие пользователи - создавать, изменять и удалять товары. По адресу `/api/categories/` - список категорий только для чтения.

API для корзины, заказов и отзывов в этот урок **не входит**. Сначала нужно понять основу на одной модели.

Цепочка:

```
GET /api/products/1/
    ↓
router → ProductViewSet (retrieve)
    ↓
permission: GET разрешён всем
    ↓
Product.objects.get(pk=1)
    ↓
ProductSerializer: объект Product → словарь Python
    ↓
Response → JSON: {"id": 1, "name": "Кружка Python", "price": "12.99", ...}
```

## Запуск

Автор курса использует **Python 3.14.3** и **Django 5.2.12**. Если virtual environment ещё не создан:

**Windows (Command Prompt):**

```bat
py -m venv venv
venv\Scripts\activate.bat
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

В `requirements.txt` появилась новая библиотека - **djangorestframework**. Если вы устанавливали зависимости из другого урока, выполните `pip install -r requirements.txt` ещё раз.

Новых моделей нет, поэтому новых миграций тоже нет. Для быстрого наполнения базы можно загрузить fixture, см. [TEST_DATA.md](../../TEST_DATA.md).

`DEBUG=True` и учебный `SECRET_KEY` подходят только для локальной разработки. Production-настройки будут отдельной темой в Lesson 17.

## Что уже было в Lesson 15

- каталог с pagination и изображениями товаров;
- authentication, профили, отзывы;
- корзина и заказы.

Всё это остаётся без изменений. API - это **дополнительный вход** к тем же данным, сайт продолжает работать как раньше.

## Шаг 1. Что такое API

До этого урока все views возвращали **HTML** - страницу, которую читает человек в браузере. Но данные магазина нужны не только людям:

- мобильному приложению магазина;
- frontend на JavaScript (React, Vue);
- другому сайту, например агрегатору цен;
- скрипту на Python, который выгружает товары в таблицу.

Этим программам не нужны меню, CSS и кнопки. Им нужны только данные в удобном формате.

**API** (Application Programming Interface) - это набор адресов, через которые одна программа получает данные от другой и отправляет их ей.

**JSON** - текстовый формат данных, который понимают почти все языки программирования. Он очень похож на словари и списки Python:

```json
{
    "id": 1,
    "name": "Кружка Python",
    "price": "12.99",
    "category": 2,
    "is_featured": true
}
```

**REST** - популярный способ устроить API. Главные идеи:

- у каждого ресурса свой адрес: `/api/products/` - все товары, `/api/products/1/` - один товар;
- действие задаётся **HTTP-методом**, а не адресом:

| Метод | Что делает | Пример |
|-------|------------|--------|
| `GET` | получить данные | `GET /api/products/` |
| `POST` | создать | `POST /api/products/` |
| `PUT` | заменить целиком | `PUT /api/products/1/` |
| `PATCH` | изменить часть полей | `PATCH /api/products/1/` |
| `DELETE` | удалить | `DELETE /api/products/1/` |

Сравните с сайтом: там для удаления был отдельный адрес `/products/1/delete/`. В REST адрес остаётся тем же, меняется только метод.

## Новая зависимость: Django REST Framework

**Зачем нужна.** Чтобы сделать API удобно и безопасно: превращать модели в JSON, проверять входящие данные, проверять права и возвращать правильные коды ответа.

**Что делает.** Django REST Framework (DRF) - самая популярная библиотека для API на Django. Она даёт serializers, API views, ViewSets, routers, permissions и страницу browsable API для просмотра API в браузере.

**Как установить.** Она уже указана в `requirements.txt`:

```text
Django==5.2.12
Pillow==13.0.0
djangorestframework==3.18.3
```

Поэтому достаточно `pip install -r requirements.txt`. Затем DRF подключается в `django_shop/settings.py` как обычное приложение:

```python
INSTALLED_APPS = [
    ...
    'django.contrib.staticfiles',
    'rest_framework',
    'shop',
]
```

**Почему не только стандартный Django.** Простой JSON можно вернуть и без DRF:

```python
from django.http import JsonResponse


def product_list_json(request):
    products = list(Product.objects.values('id', 'name', 'price'))
    return JsonResponse(products, safe=False)
```

Для чтения это работает. Но для настоящего API пришлось бы вручную писать: разбор JSON из запроса, валидацию полей, ответы с ошибками, проверку прав, коды 201/204/400/403 и отдельный view на каждое действие. DRF уже решает все эти задачи стандартным способом, поэтому почти все Django-проекты с API используют именно его.

## Новые и изменённые файлы

| Файл | Зачем |
|------|-------|
| `requirements.txt` | добавлена библиотека djangorestframework |
| `django_shop/settings.py` | `'rest_framework'` в `INSTALLED_APPS` |
| `shop/serializers.py` | **новый**: `CategorySerializer` и `ProductSerializer` |
| `shop/api_views.py` | **новый**: `category_list` и `ProductViewSet` |
| `shop/urls.py` | router и адреса `/api/...` |
| `shop/templates/shop/base.html` | ссылка «API» в подвале сайта |
| `shop/tests.py` | проверки API: чтение, права, создание, ошибки |

API views лежат в отдельном файле `api_views.py`, а не в `views.py`. Так HTML-страницы и JSON-адреса не смешиваются, и каждый файл остаётся коротким.

## Шаг 2. Serializer

**Serializer** - класс DRF, который делает две работы:

1. **Объект → JSON.** Превращает `Product` в словарь, который можно отправить как JSON.
2. **JSON → объект.** Проверяет данные из запроса и сохраняет их в модель.

Это очень похоже на `ModelForm` из Lesson 07. `ModelForm` строит HTML-форму по модели, а `ModelSerializer` строит JSON-представление по модели:

| | `ModelForm` | `ModelSerializer` |
|---|-------------|-------------------|
| Описывает | HTML-форму | JSON-данные |
| Настройка | `class Meta: model, fields` | `class Meta: model, fields` |
| Проверка данных | `form.is_valid()` | `serializer.is_valid()` |
| Ошибки | `form.errors` | `serializer.errors` |
| Сохранение | `form.save()` | `serializer.save()` |

Файл `shop/serializers.py`:

```python
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'description']


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'price',
            'description',
            'category',
            'image',
            'is_featured',
            'created_at',
        ]
        read_only_fields = ['image']
```

Что получится в JSON:

| Поле | В JSON | Почему так |
|------|--------|-----------|
| `price` | `"12.99"` (строка) | `Decimal` передаётся строкой, чтобы не потерять копейки при округлении |
| `category` | `2` | ForeignKey отдаётся как ID связанной категории |
| `image` | `"http://127.0.0.1:8000/media/products/mug.png"` или `null` | полный адрес картинки из Lesson 15 |
| `created_at` | `"2026-01-15T13:00:00+03:00"` | дата в стандартном формате ISO 8601 |

`created_at` нельзя изменить через API: у поля в модели стоит `auto_now_add=True`, и DRF сам делает его «только для чтения». `id` тоже только для чтения.

`image` мы сделали только для чтения вручную (`read_only_fields`). Загрузка файлов через API работает иначе, чем JSON, и это отдельная тема. Картинку по-прежнему загружают на сайте или в Admin, а API отдаёт её адрес.

Проверки из модели работают и в API. Например, `MinValueValidator` на `price` из Lesson 05 не даст создать товар с ценой `0`.

## Шаг 3. Первый API view: список категорий

Начнём с простого - функция, похожая на обычный view. Файл `shop/api_views.py`:

```python
from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(['GET'])
def category_list(request):
    categories = Category.objects.all()
    serializer = CategorySerializer(categories, many=True)
    return Response(serializer.data)
```

Построчно:

- `@api_view(['GET'])` - превращает функцию в API view и разрешает только `GET`. На `POST` DRF сам ответит `405 Method Not Allowed`;
- `CategorySerializer(categories, many=True)` - `many=True` значит «сериализовать список объектов, а не один»;
- `serializer.data` - готовые данные (список словарей);
- `Response` - ответ DRF. Он сам превратит данные в JSON (или в HTML-страницу browsable API, если открыть адрес в браузере).

Сравните с обычным view:

```python
def products(request):
    ...
    return render(request, 'shop/products.html', context)
```

Структура та же: получить данные из базы и вернуть ответ. Только вместо шаблона - serializer, а вместо `render()` - `Response`.

Адрес в `shop/urls.py`:

```python
path('api/categories/', api_views.category_list, name='api_category_list'),
```

## Шаг 4. ViewSet: CRUD для товаров

Для категорий нужен был один адрес и одно действие. Для товаров нужен полный CRUD, как на сайте в Lesson 07. Писать пять функций не придётся - для этого есть **ViewSet**:

```python
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
```

`ModelViewSet` - класс DRF, который по `queryset` и `serializer_class` сам создаёт все действия CRUD:

| Действие ViewSet | Метод и адрес | Что делает | Код ответа |
|------------------|---------------|------------|------------|
| `list` | `GET /api/products/` | список товаров | 200 |
| `create` | `POST /api/products/` | создать товар | 201 |
| `retrieve` | `GET /api/products/1/` | один товар | 200 |
| `update` | `PUT /api/products/1/` | заменить все поля | 200 |
| `partial_update` | `PATCH /api/products/1/` | изменить часть полей | 200 |
| `destroy` | `DELETE /api/products/1/` | удалить товар | 204 |

Если товара нет, DRF ответит `404`. Если данные неправильные, например цена `0`, - `400` и описание ошибок:

```json
{
    "price": ["Убедитесь, что это значение больше либо равно 0.01."]
}
```

**Удаление товара из заказа.** В Lesson 13 мы запретили удалять товар, который уже есть в заказах (`on_delete=models.PROTECT`). В API действует то же правило. Метод `destroy` переопределён:

```python
def destroy(self, request, *args, **kwargs):
    product = self.get_object()
    if product.order_items.exists():
        return Response(
            {'detail': 'Нельзя удалить товар: он уже есть в заказах.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    product.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
```

Без этой проверки база отказалась бы удалять товар, и клиент получил бы непонятную ошибку `500`. Логика та же, что во view `product_delete` на сайте.

## Шаг 5. Router: URL для ViewSet

ViewSet содержит шесть действий, и им нужны два адреса: `/api/products/` и `/api/products/<id>/`. Писать их вручную не нужно - это делает **router**:

```python
from django.urls import include, path
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register('products', api_views.ProductViewSet, basename='api-product')

urlpatterns = [
    ...
    path('api/categories/', api_views.category_list, name='api_category_list'),
    path('api/', include(router.urls)),
]
```

- `router.register('products', ...)` - префикс адреса и ViewSet;
- `basename='api-product'` - начало имён URL. Router создаст имена `api-product-list` и `api-product-detail`. Префикс `api-` нужен, чтобы имена не путались с сайтом, где уже есть `product_detail`;
- `include(router.urls)` - подключение созданных адресов под `api/`, как `include()` из Lesson 02.

Что создаст router:

| Адрес | Имя URL | Действия |
|-------|---------|----------|
| `/api/` | `api-root` | список всех ресурсов router |
| `/api/products/` | `api-product-list` | `list`, `create` |
| `/api/products/<id>/` | `api-product-detail` | `retrieve`, `update`, `partial_update`, `destroy` |

`DefaultRouter` дополнительно создаёт корневую страницу `/api/` со ссылками на зарегистрированные ViewSets. Категорий там нет: `category_list` - обычная функция, а не ViewSet, поэтому router о ней не знает.

Имена URL работают как обычно: `{% url 'api-root' %}` в подвале `base.html` ведёт на `/api/`.

## Шаг 6. Permissions: кто может менять данные

Сайт уже работает по правилу из Lesson 09: смотреть товары могут все, добавлять и изменять - только вошедшие пользователи. В API то же правило задаётся одной строкой:

```python
permission_classes = [permissions.IsAuthenticatedOrReadOnly]
```

**Permission** (разрешение) - класс DRF, который перед выполнением действия отвечает на вопрос «можно ли этому пользователю это сделать?». `IsAuthenticatedOrReadOnly` означает:

| Кто | `GET` (чтение) | `POST`, `PUT`, `PATCH`, `DELETE` |
|-----|----------------|----------------------------------|
| анонимный посетитель | да | нет, ответ `403` |
| вошедший пользователь | да | да |

`GET`, `HEAD` и `OPTIONS` называются **безопасными методами**: они ничего не меняют в базе.

Анонимный пользователь при попытке создать товар получит:

```json
{
    "detail": "Учетные данные не были предоставлены."
}
```

Это **authentication** (Lesson 09): DRF проверяет, кто вы. Как и на сайте, любой вошедший пользователь может менять любой товар - у товаров нет владельца. Проверка «свой / чужой объект» (**authorization**, Lesson 11) для товаров в учебном магазине не нужна.

**Как API узнаёт пользователя.** По умолчанию DRF понимает два способа:

- **Session** - вы вошли на сайте через `/accounts/login/`, и браузер отправляет session cookie. Так работает browsable API в браузере;
- **Basic** - логин и пароль передаются в каждом запросе. Так удобно проверять API из командной строки через `curl`.

**Важно:** если у ViewSet не указать `permission_classes`, DRF по умолчанию разрешает **всё и всем** (`AllowAny`). Тогда любой анонимный посетитель сможет удалить товары. Поэтому permissions нужно указывать всегда.

## Шаг 7. Browsable API

Откройте в браузере `http://127.0.0.1:8000/api/products/`. Вместо голого текста вы увидите страницу DRF - **browsable API**: JSON с подсветкой, ссылки, а для вошедшего пользователя - форма для создания товара.

DRF смотрит, кто спрашивает:

- браузер просит HTML - DRF показывает browsable API;
- программа просит JSON - DRF отдаёт чистый JSON.

Чтобы увидеть чистый JSON в браузере, добавьте к адресу `?format=json`:

```text
http://127.0.0.1:8000/api/products/?format=json
```

Чтобы в browsable API появились формы для создания и изменения, войдите на сайте через **Вход**, а затем откройте `/api/products/`.

## Коды ответа

| Код | Название | Когда в нашем API |
|-----|----------|-------------------|
| `200` | OK | успешный `GET`, `PUT`, `PATCH` |
| `201` | Created | товар создан через `POST` |
| `204` | No Content | товар удалён, тело ответа пустое |
| `400` | Bad Request | неправильные данные или товар есть в заказах |
| `403` | Forbidden | анонимный пользователь пытается изменить данные |
| `404` | Not Found | товара с таким ID нет |
| `405` | Method Not Allowed | `POST` на `/api/categories/` |

Программа, которая пользуется API, сначала смотрит на код ответа, а уже потом читает JSON.

## Дополнительно

Этот блок не обязателен для выполнения урока.

**Pagination в API.** В Lesson 14 мы разбили список товаров на страницы. В DRF это включается настройкой в `settings.py`:

```python
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 4,
}
```

Тогда ответ станет словарём с полями `count`, `next`, `previous` и `results`. В уроке мы не включаем pagination, чтобы ответ оставался простым списком.

**Права по умолчанию.** В `settings.py` можно задать `DEFAULT_PERMISSION_CLASSES`, и он будет применяться ко всем API views, где `permission_classes` не указан. Это страховка от ошибки `AllowAny`, описанной в шаге 6.

**Токены.** Мобильные приложения обычно не используют session и Basic. Вместо этого они получают **токен** - длинную строку, которая заменяет пароль. В DRF для этого есть `TokenAuthentication`, а для JWT - отдельные библиотеки.

**Basic и HTTPS.** Basic передаёт пароль в каждом запросе. Локально это нормально, но на настоящем сайте так можно делать только через HTTPS.

## Проверка

1. Загрузите fixture или создайте несколько товаров.
2. Откройте `/api/` - корневая страница API со ссылкой на `products`.
3. Откройте `/api/products/` и `/api/products/1/`.
4. Откройте `/api/categories/` и `/api/products/?format=json`.
5. Не входя на сайт, попробуйте отправить форму в browsable API - формы нет, а запрос через `curl` (ниже) вернёт `403`.
6. Войдите на сайте, откройте `/api/products/`, создайте товар через форму внизу страницы.
7. Откройте этот товар на сайте `/products/<id>/` - он там есть, это те же данные.

**Проверка через curl.** `curl` - программа для HTTP-запросов из командной строки. В Windows 10 и 11 она уже установлена.

Список товаров:

```bash
curl http://127.0.0.1:8000/api/products/
```

Создание товара с логином и паролем (Basic). Замените `roman` и `PASSWORD` на свои данные. В примере имя товара латиницей: русские буквы в командной строке Windows могут сломаться из-за кодировки.

**Windows (Command Prompt):**

```bat
curl -u roman:PASSWORD -X POST -H "Content-Type: application/json" -d "{\"name\": \"Mug\", \"price\": \"5.00\"}" http://127.0.0.1:8000/api/products/
```

**Linux / macOS:**

```bash
curl -u roman:PASSWORD -X POST -H "Content-Type: application/json" -d '{"name": "Mug", "price": "5.00"}' http://127.0.0.1:8000/api/products/
```

В PowerShell слово `curl` означает другую команду, поэтому пишите `curl.exe`. Проще выполнить пример в Command Prompt.

| Действие | Ожидание |
|----------|----------|
| `GET /api/products/` | 200, список товаров в JSON |
| `GET /api/products/999/` | 404 |
| `POST /api/categories/` | 405 |
| `POST /api/products/` без входа | 403 |
| `POST /api/products/` с логином | 201, товар создан |
| `POST` с ценой `0` | 400, ошибка в поле `price` |
| `DELETE` товара из заказа | 400, товар остаётся |
| `DELETE` обычного товара с логином | 204 |

Сайт, корзина, заказы и изображения работают как в Lesson 15.

## Тесты

```bash
python manage.py test
```

Новые классы `CategoryApiTests` и `ProductApiTests` используют `APIClient` из DRF. Это тестовый клиент, похожий на `Client` из прошлых уроков, но удобный для JSON-запросов. Метод `force_authenticate(user=...)` позволяет выполнить запрос от имени пользователя без пароля.

Тесты проверяют:

- `/api/categories/` отдаёт JSON и не принимает `POST`;
- анонимный пользователь может читать товары, но не может создавать и удалять;
- вошедший пользователь может создать, изменить и удалить товар;
- цена передаётся строкой, категория - ID, картинка - полным адресом или `null`;
- неправильная цена даёт `400`;
- картинку нельзя подменить через API;
- товар из заказа нельзя удалить через API;
- вход на сайте (session) работает и для API.

Тесты pagination, изображений, корзины и заказов из Lessons 12-15 сохранены как регрессионные проверки.

## Проверь себя

1. Чем API отличается от обычной HTML-страницы и кому он нужен?
2. Что общего у `ModelSerializer` и `ModelForm`?
3. Какие действия создаёт `ModelViewSet` и какие URL для них делает router?
4. Что произойдёт, если забыть `permission_classes` у ViewSet?
5. Почему успешное создание возвращает `201`, а удаление - `204`?

## Итог урока

У магазина есть REST API: `ModelSerializer`, `@api_view`, `ModelViewSet`, `DefaultRouter`, `IsAuthenticatedOrReadOnly` и JSON-ответы с правильными кодами.

## Домашнее задание

1. Добавьте адрес `/api/categories/<id>/`, который возвращает одну категорию. Используйте `@api_view(['GET'])` и `get_object_or_404`.
2. Сделайте API отзывов только для чтения: `ReviewSerializer` и `ReadOnlyModelViewSet`, зарегистрированный в router под префиксом `reviews`. Проверьте, что `POST` на `/api/reviews/` возвращает `405`.

## После этого урока

Вы должны уметь:

- объяснить, что такое API, REST и JSON;
- установить и подключить Django REST Framework;
- описать данные модели через `ModelSerializer`;
- написать простой API view с `@api_view` и `Response`;
- сделать CRUD через `ModelViewSet` и подключить его router;
- ограничить изменение данных через `permission_classes`;
- понимать основные HTTP-методы и коды ответа.

## Следующий урок

Lesson 17 - Production пока в разработке, поэтому ссылки на папку ещё нет.

## Предыдущий урок

[Lesson 15 - Images](../15-images/README.md)
