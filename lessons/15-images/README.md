# Lesson 15 - Images (изображения товаров)

Пятнадцатый урок курса Django for Beginners. Вы продолжите проект из Lesson 14 и добавите товарам **изображения**: загрузку через форму и показ на сайте.

**Главная тема урока:** загрузка файлов пользователем - `ImageField`, `MEDIA_ROOT` и `MEDIA_URL`.

## Что нужно знать до урока

Модели и миграции (Lesson 05), `ModelForm` и POST-формы (Lesson 07), static files и `{% static %}` (Lesson 04).

## Что не нужно запоминать

Как именно Django сохраняет файл на диск и как устроен `multipart/form-data` внутри. Достаточно запомнить три вещи: у формы есть `enctype`, во view передаётся `request.FILES`, а в шаблоне берётся `product.image.url`.

## Что изучается в этом уроке

- чем media files отличаются от static files;
- библиотека Pillow и зачем она нужна;
- настройки `MEDIA_ROOT` и `MEDIA_URL`;
- поле модели `ImageField` и параметр `upload_to`;
- форма с загрузкой файла: `enctype="multipart/form-data"`;
- `request.FILES` во view;
- показ изображения в шаблоне через `{{ product.image.url }}`;
- раздача загруженных файлов при разработке.

## Цель урока

**Главное:** при создании или редактировании товара можно выбрать картинку, а сайт показывает её на странице товара и в списке `/products/`.

Изменение размера картинок, несколько фото у товара и облачные хранилища в этот урок **не входят**.

Цепочка:

```
форма товара (enctype="multipart/form-data")
    ↓
POST: текстовые поля в request.POST, файл в request.FILES
    ↓
ProductForm(request.POST, request.FILES) → form.save()
    ↓
файл: media/products/mug.png
база: Product.image = 'products/mug.png'
    ↓
шаблон: {{ product.image.url }} → /media/products/mug.png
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

В этом уроке в `requirements.txt` появилась новая библиотека - **Pillow**. Если вы раньше устанавливали зависимости из другого урока, всё равно выполните `pip install -r requirements.txt` ещё раз.

Fixture из [TEST_DATA.md](../../TEST_DATA.md) по-прежнему загружает категории и товары, но **без** картинок. Картинки - это файлы, а не строки в JSON, поэтому их нужно загрузить самостоятельно через форму товара или Admin.

`DEBUG=True` и учебный `SECRET_KEY` подходят только для локальной разработки. Production-настройки будут отдельной темой в Lesson 17.

## Что уже было в Lesson 14

- каталог с pagination, категории, отзывы;
- authentication, профили, ownership отзывов;
- корзина в session и заказы.

Всё это остаётся. В этом уроке у `Product` появляется одно новое поле.

## Новая зависимость: Pillow

**Зачем нужна.** Поле `ImageField` должно проверить, что загруженный файл действительно картинка, а не, например, текстовый файл с расширением `.png`. Сам Django не умеет читать изображения, для этого он использует библиотеку Pillow.

**Что делает.** Pillow - самая популярная Python-библиотека для работы с изображениями: открывает PNG, JPEG, GIF, WebP и другие форматы, узнаёт размер, умеет менять размер и формат. В нашем уроке Django использует только проверку файла.

**Как установить.** Она уже указана в `requirements.txt`:

```text
Django==5.2.12
Pillow==13.0.0
```

Поэтому достаточно обычной команды `pip install -r requirements.txt`.

**Почему не только стандартный Django.** В Django есть поле `FileField` для любых файлов, и оно работает без Pillow. Но `FileField` примет любой файл, даже `.exe`. `ImageField` - это `FileField` с проверкой «это изображение», и эту проверку Django поручает Pillow. Если Pillow не установлена, `python manage.py check` покажет ошибку `Cannot use ImageField because Pillow is not installed`.

## Новые и изменённые файлы

| Файл | Зачем |
|------|-------|
| `requirements.txt` | добавлена библиотека Pillow |
| `django_shop/settings.py` | `MEDIA_URL` и `MEDIA_ROOT` |
| `django_shop/urls.py` | раздача media-файлов при разработке |
| `shop/models.py` | поле `Product.image` |
| `shop/migrations/0007_product_image.py` | новая колонка `image` в таблице товаров |
| `shop/forms.py` | поле `image` в `ProductForm` |
| `shop/views.py` | `request.FILES` в `product_create` и `product_update` |
| `shop/templates/shop/product_form.html` | `enctype="multipart/form-data"` |
| `shop/templates/shop/product_detail.html` | большое изображение товара |
| `shop/templates/shop/products.html` | маленькое изображение в списке |
| `shop/static/shop/css/style.css` | размеры изображений |
| `shop/tests.py` | проверки загрузки, показа и неправильного файла |

## Шаг 1. Static files и media files

С Lesson 04 в проекте есть **static files** - CSS, JavaScript и логотип. Теперь появляются **media files**. Это тоже файлы, но у них другое происхождение:

| | Static files | Media files |
|---|--------------|-------------|
| Кто создаёт | разработчик | пользователи сайта |
| Примеры | `style.css`, `logo.svg` | фото товаров, аватарки |
| Где лежат | `shop/static/` | `media/` |
| Попадают в Git | да, это часть кода | нет, это данные |
| Настройки | `STATIC_URL` | `MEDIA_URL`, `MEDIA_ROOT` |
| В шаблоне | `{% static 'shop/css/style.css' %}` | `{{ product.image.url }}` |

Media files похожи на записи в базе: у каждого ученика свои товары и свои картинки. Поэтому папка `media/` указана в `.gitignore` и не попадает в репозиторий, как и `db.sqlite3`.

## Шаг 2. MEDIA_ROOT и MEDIA_URL

В `django_shop/settings.py` сразу после `STATIC_URL` добавлены две настройки:

```python
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

- `MEDIA_ROOT` - папка **на диске**, куда Django сохраняет загруженные файлы. Здесь это папка `media/` рядом с `manage.py`.
- `MEDIA_URL` - начало **адреса** в браузере, по которому эти файлы открываются: `/media/...`.

Папку `media/` не нужно создавать вручную: Django создаст её сам при первой загрузке.

## Шаг 3. Раздача media-файлов при разработке

Сохранить файл мало: браузер должен его получить. Static files `runserver` раздаёт автоматически, а media files - нет. Поэтому в `django_shop/urls.py` добавлена строка:

```python
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('shop.urls')),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

Функция `static()` добавляет URL-шаблон: адрес `/media/products/mug.png` → файл `media/products/mug.png`.

Важно: `static()` работает **только при `DEBUG = True`**. При `DEBUG = False` она возвращает пустой список. Отдавать файлы через Django медленно и небезопасно, поэтому в production этим занимается веб-сервер. Это тема production-урока.

## Шаг 4. Поле ImageField

В модели `Product` появилось поле:

```python
image = models.ImageField('изображение', upload_to='products/', blank=True)
```

- `ImageField` - поле для картинки. Pillow проверяет, что загруженный файл - изображение;
- `upload_to='products/'` - подпапка внутри `MEDIA_ROOT`. Все картинки товаров попадут в `media/products/`;
- `blank=True` - картинка не обязательна. У старых товаров её нет, и форма не потребует её заполнять.

**Что хранится в базе.** Сама картинка в базу **не** записывается. В колонке `image` лежит только путь к файлу - строка:

```text
База данных:  Product.image = 'products/mug.png'
Диск:         media/products/mug.png
Адрес:        /media/products/mug.png
```

Если загрузить второй файл с таким же именем, Django не перезапишет первый, а добавит к имени случайные символы: `mug_a1B2c3D.png`.

Новое поле в модели - значит, нужна миграция:

```bash
python manage.py makemigrations
python manage.py migrate
```

В уроке миграция уже есть: `shop/migrations/0007_product_image.py`. Для существующих товаров Django запишет в колонку пустую строку, то есть «картинки нет».

## Шаг 5. Форма с файлом

В `ProductForm` добавлено поле `image`:

```python
fields = ['category', 'name', 'price', 'description', 'image', 'is_featured']
```

`ModelForm` сам создаст для него поле выбора файла. Но есть две вещи, которые нужно сделать вручную, иначе файл **молча потеряется**.

**1. `enctype` у формы.** Обычная HTML-форма отправляет только текст. Чтобы браузер отправил и содержимое файла, у `<form>` нужен атрибут `enctype`:

```html
<form method="post" enctype="multipart/form-data" class="product-form">
    {% csrf_token %}
    ...
</form>
```

**2. `request.FILES` во view.** Django складывает текстовые поля в `request.POST`, а файлы - отдельно в `request.FILES`. Форме нужно передать оба:

```python
@login_required
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        ...


@login_required
def product_update(request, pk):
    ...
        form = ProductForm(request.POST, request.FILES, instance=product)
```

Если забыть любое из двух, форма будет валидной (картинка ведь не обязательна), товар сохранится, но без изображения. Ошибки не будет, поэтому эти две строки стоит проверять первыми.

**Редактирование.** На странице «Редактировать товар» Django показывает виджет `ClearableFileInput`: текущий файл, галочку «Очистить» и кнопку выбора нового файла.

| Что сделал пользователь | Результат |
|-------------------------|-----------|
| не выбрал новый файл | старая картинка остаётся |
| выбрал новый файл | у товара новая картинка |
| поставил галочку «Очистить» | у товара больше нет картинки |

**Неправильный файл.** Если выбрать текстовый файл, даже переименованный в `.png`, форма покажет ошибку под полем «Изображение». Это работа Pillow.

## Шаг 6. Показ изображения в шаблоне

На странице товара (`product_detail.html`):

```html
{% if product.image %}
    <img src="{{ product.image.url }}" alt="{{ product.name }}" class="product-image">
{% endif %}
```

- `product.image.url` - готовый адрес файла: `MEDIA_URL` + путь из базы = `/media/products/mug.png`;
- `{% if product.image %}` - у товара может не быть картинки. Если вызвать `.url` у пустого поля, Django выбросит ошибку `ValueError`, поэтому проверка обязательна;
- `alt` - текст вместо картинки, если она не загрузилась. Его также читают программы для незрячих пользователей.

В списке `/products/` (`products.html`) та же проверка, только картинка маленькая и ведёт на страницу товара:

```html
{% if product.image %}
    <a href="{% url 'product_detail' product.pk %}">
        <img src="{{ product.image.url }}" alt="{{ product.name }}" class="product-thumb">
    </a>
{% endif %}
```

Классы `.product-thumb` (квадрат 120 на 120) и `.product-image` (до 420 пикселей в ширину) добавлены в `style.css`. Свойство `object-fit: cover` обрезает миниатюру до квадрата и не растягивает картинку.

## Шаг 7. Изображения в Django Admin

В `admin.py` ничего менять не нужно. `ProductAdmin` не ограничивает список полей, поэтому новое поле `image` само появилось в форме товара в Admin - с тем же виджетом выбора файла.

Чтобы открыть Admin в новом проекте урока, сначала создайте администратора:

```bash
python manage.py createsuperuser
```

## Дополнительно

Этот блок не обязателен для выполнения урока.

**Старые файлы не удаляются.** Если удалить товар, заменить картинку или нажать «Очистить», Django удалит или изменит только строку в базе. Сам файл останется в `media/products/`. Это сделано специально: Django не знает, использует ли этот файл кто-то ещё. В реальных проектах старые файлы чистят отдельной командой или сторонней библиотекой.

**Размер файла.** Django не ограничивает размер загружаемой картинки. Ограничение обычно ставят на веб-сервере или пишут свою проверку в форме (`clean_image`).

**Изменение размера.** Pillow умеет уменьшать картинки и делать миниатюры. В уроке мы этого не делаем: CSS просто показывает картинку в нужном размере, а файл остаётся оригинальным.

## Проверка

1. Войдите в аккаунт.
2. Откройте товар, нажмите **Редактировать** и выберите картинку (PNG или JPEG).
3. Нажмите **Сохранить** - на странице товара появилось изображение.
4. Откройте `/products/` - у товара миниатюра.
5. Проверьте, что появился файл `media/products/имя_файла`.
6. Отредактируйте товар ещё раз, не выбирая файл, - картинка осталась.
7. Поставьте галочку «Очистить» и сохраните - картинка исчезла.

| Действие | Ожидание |
|----------|----------|
| сохранить товар с картинкой | файл в `media/products/`, картинка на странице |
| сохранить товар без картинки | товар сохранён, картинки нет, ошибок нет |
| выбрать текстовый файл | ошибка под полем «Изображение», товар не сохранён |
| редактировать без нового файла | старая картинка остаётся |
| галочка «Очистить» | у товара нет картинки |
| открыть `/media/products/имя_файла` | картинка открывается в браузере |

Pagination, корзина, заказы, отзывы и профиль работают как в Lesson 14.

## Тесты

```bash
python manage.py test
```

Новый класс `ProductImageTests` проверяет:

- форма товара содержит `enctype="multipart/form-data"`;
- товар с картинкой сохраняется, файл попадает в `products/`;
- товар без картинки сохраняется и показывается без `<img>`;
- текстовый файл с расширением `.png` отклоняется формой;
- картинка видна на странице товара и в списке;
- редактирование без нового файла не стирает старую картинку;
- галочка «Очистить» убирает картинку у товара.

Тестовые картинки создаются прямо в тесте с помощью Pillow и сохраняются во временную папку (`override_settings(MEDIA_ROOT=...)`), а не в `media/` урока.

Тесты pagination, корзины и заказов из Lessons 12-14 сохранены как регрессионные проверки.

## Проверь себя

1. Чем media files отличаются от static files?
2. Что хранится в базе данных в поле `image`: сама картинка или что-то другое?
3. Что произойдёт, если забыть `enctype="multipart/form-data"` в форме?
4. Зачем `ImageField` нужна библиотека Pillow?
5. Почему `static(settings.MEDIA_URL, ...)` в `urls.py` не подходит для production?

## Итог урока

У товаров есть изображения: `ImageField`, `MEDIA_ROOT`, `MEDIA_URL`, форма с `multipart/form-data`, `request.FILES` и показ через `product.image.url`.

## Домашнее задание

1. Покажите миниатюры товаров в блоке «Избранные товары» на главной странице.
2. Добавьте изображение категории: поле `ImageField` у модели `Category` с `upload_to='categories/'`, миграцию и показ картинки на главной. Загрузите картинки через Admin.

## После этого урока

Вы должны уметь:

- объяснить разницу между static files и media files;
- настроить `MEDIA_ROOT` и `MEDIA_URL`;
- добавить в модель `ImageField` и создать миграцию;
- сделать форму с загрузкой файла (`enctype` и `request.FILES`);
- показать загруженное изображение в шаблоне;
- понимать, зачем проекту новая зависимость Pillow.

## Следующий урок

Lesson 16 - REST API пока в разработке, поэтому ссылки на папку ещё нет.

## Предыдущий урок

[Lesson 14 - Pagination](../14-pagination/README.md)
