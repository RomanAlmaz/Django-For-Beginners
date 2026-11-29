# Lesson 17 - Production (подготовка к запуску на сервере)

Семнадцатый и последний урок курса Django for Beginners. Вы продолжите проект из Lesson 16 и подготовите магазин к запуску **не на своём компьютере для разработки, а на сервере для настоящих посетителей**.

**Главная тема урока:** базовая production-конфигурация - секреты в `.env`, `DEBUG=False`, `ALLOWED_HOSTS`, `collectstatic` и WSGI-сервер вместо `runserver`.

## Что нужно знать до урока

`settings.py` и `wsgi.py` (Lesson 00), static files (Lesson 04), media files (Lesson 15), страницы 404 через `get_object_or_404` (Lesson 07).

## Что не нужно запоминать

Все security-настройки из `check --deploy` и то, как устроен WSGI внутри. Главное - понять пять правил: секреты не в коде, `DEBUG` выключен, `ALLOWED_HOSTS` заполнен, static files собраны, сайт запускает настоящий сервер, а не `runserver`.

## Что изучается в этом уроке

- чем development отличается от production;
- переменные окружения и файл `.env` (библиотека python-dotenv);
- почему `SECRET_KEY` нельзя хранить в `settings.py`;
- `DEBUG=False` и что он меняет;
- `ALLOWED_HOSTS`;
- `STATIC_ROOT` и команда `collectstatic`;
- WhiteNoise - раздача static files без `runserver`;
- WSGI-сервер Waitress (и Gunicorn на Linux);
- проверка `python manage.py check --deploy`.

## Цель урока

**Главное:** запустить магазин локально в production-режиме: с `DEBUG=False`, секретным ключом из `.env`, собранными static files и сервером Waitress. При этом в режиме разработки всё должно работать как раньше.

В этот урок **не входят**: PostgreSQL, Docker, Redis, nginx, настройка HTTPS и инструкции для конкретного хостинга. Каждая из этих тем - отдельный большой материал. В конце README есть обзор, куда двигаться дальше.

Цепочка:

```
.env (секреты и настройки, не в Git)
    ↓
settings.py читает их через os.environ
    ↓
collectstatic → папка staticfiles/
    ↓
waitress-serve django_shop.wsgi:application
    ↓
WhiteNoise отдаёт CSS, Django отдаёт страницы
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
```

**Новый шаг: файл `.env`.** Без него проект не запустится. Скопируйте образец:

**Windows (Command Prompt):**

```bat
copy .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Создайте новый секретный ключ:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Откройте `.env` в редакторе и вставьте ключ вместо `replace-me-with-a-new-random-key`, оставив одинарные кавычки:

```text
DJANGO_SECRET_KEY='сюда-вставьте-ключ'
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

Дальше как обычно:

```bash
python manage.py migrate
python manage.py runserver
```

С `DJANGO_DEBUG=True` это обычный режим разработки, как во всех прошлых уроках. Production-режим включается в шаге 9.

## Что уже было в Lesson 16

- каталог с pagination и изображениями;
- authentication, профили, отзывы, корзина, заказы;
- REST API на Django REST Framework.

Код магазина не меняется. Меняются только настройки и способ запуска.

## Новые зависимости

В этом уроке три новые библиотеки. Все уже указаны в `requirements.txt`:

```text
Django==5.2.12
Pillow==13.0.0
djangorestframework==3.18.3
python-dotenv==1.2.4
whitenoise==6.12.0
waitress==3.0.2
```

**python-dotenv.** Читает файл `.env` и кладёт его строки в переменные окружения. Django умеет читать переменные окружения через стандартный модуль `os`, но сам не умеет загружать их из файла. Без python-dotenv пришлось бы задавать каждую переменную вручную в терминале перед каждым запуском.

**WhiteNoise.** Отдаёт static files (CSS, JavaScript, картинки интерфейса), когда `DEBUG=False`. Сам Django в production static files не раздаёт - это делает отдельный веб-сервер (например, nginx). WhiteNoise позволяет обойтись без него: static files отдаёт само Django-приложение, быстро и с правильными заголовками кеширования.

**Waitress.** Production-сервер, который запускает Django-приложение вместо `runserver`. В Django нет своего production-сервера: `runserver` предназначен только для разработки. Waitress написан на чистом Python и одинаково работает на Windows, Linux и macOS. Поэтому в курсе выбран именно он, а не популярный Gunicorn: Gunicorn не запускается на Windows. Подробнее - в шаге 7.

## Новые и изменённые файлы

| Файл | Зачем |
|------|-------|
| `requirements.txt` | python-dotenv, whitenoise, waitress |
| `django_shop/settings.py` | `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` из окружения, WhiteNoise, `STATIC_ROOT` |
| `.env.example` | **новый**: образец настроек, хранится в Git |
| `.env` | **создаёте вы**: настоящие значения, в Git не попадает |
| `shop/tests.py` | проверки production-настроек |
| `.gitignore` (в корне репозитория) | добавлены `.env` и `staticfiles/` |

## Шаг 1. Development и production

До сих пор сайт работал в режиме **development** (разработка): его видели только вы, на своём компьютере. **Production** - режим, в котором сайт открывают настоящие посетители через интернет. Требования к этим режимам разные:

| | Development | Production |
|---|-------------|------------|
| Кто открывает сайт | только разработчик | кто угодно в интернете |
| `DEBUG` | `True` | `False` |
| Ошибка на странице | подробный отчёт с кодом и настройками | короткая страница без деталей |
| Сервер | `python manage.py runserver` | Waitress или Gunicorn |
| Static files отдаёт | `runserver` | WhiteNoise или nginx |
| `SECRET_KEY` | любой, можно учебный | секретный, только на сервере |

Один и тот же код должен работать в обоих режимах. Различаются только **настройки**. Поэтому настройки, которые зависят от режима, мы выносим из кода в переменные окружения.

## Шаг 2. SECRET_KEY и файл .env

**Что такое SECRET_KEY.** Это длинная случайная строка. Django использует её, чтобы подписывать данные, которым нужно доверять: session cookie, CSRF-токены, ссылки для сброса пароля. Кто знает ключ, может подделать эти подписи, например выдать себя за другого пользователя.

**Почему ключ в коде - проблема.** В Lessons 00-16 ключ записан прямо в `settings.py`. Для учёбы это нормально: так его создаёт `startproject`. Но этот репозиторий публичный, и ключ видят все. Даже если удалить его из файла, он останется в истории Git. Поэтому старый ключ считается **скомпрометированным**, и в production нужен новый, который никогда не попадал в Git.

**Переменные окружения.** Это пары «имя = значение», которые операционная система передаёт программе при запуске. Код читает их, но сами значения в коде не хранятся. На сервере у них будут одни значения, на вашем компьютере - другие.

**Файл `.env`.** Задавать переменные вручную перед каждым запуском неудобно. Поэтому их записывают в файл `.env` рядом с `manage.py`:

```text
DJANGO_SECRET_KEY='...'
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

В Git попадает только `.env.example` - образец с ненастоящими значениями. Настоящий `.env` указан в `.gitignore`.

**Как settings.py читает `.env`:**

```python
import os

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / '.env')

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    raise ImproperlyConfigured(
        'Не задан DJANGO_SECRET_KEY. Создайте файл .env по образцу .env.example.'
    )
```

- `load_dotenv(...)` - читает `.env` и добавляет его строки в переменные окружения. Если переменная уже задана в системе, `load_dotenv` её не перезаписывает;
- `os.environ.get('DJANGO_SECRET_KEY')` - читает переменную. Если её нет, вернёт `None`;
- `ImproperlyConfigured` - если ключа нет, Django сразу остановится с понятным сообщением. Лучше упасть при запуске, чем работать с пустым или учебным ключом.

В `.env` ключ записан в одинарных кавычках: в случайном ключе бывают символы `#` и `$`, а кавычки говорят python-dotenv прочитать строку как есть.

## Шаг 3. DEBUG=False

С `DEBUG=True` Django при ошибке показывает подробную жёлтую страницу: traceback, кусок кода, список URL и часть настроек. Разработчику это помогает, а злоумышленнику подсказывает, как устроен сайт.

В `settings.py`:

```python
DEBUG = os.environ.get('DJANGO_DEBUG', 'False') == 'True'
```

- переменные окружения - это всегда **строки**, поэтому сравниваем со строкой `'True'`;
- если переменную забыли задать, используется `'False'`. Это безопасное значение по умолчанию: забытая настройка не включит режим отладки на сервере.

Что меняется при `DEBUG=False`:

| | `DEBUG=True` | `DEBUG=False` |
|---|--------------|---------------|
| Страница 404 | техническая страница с подробностями, например списком URL | короткая страница «Not Found» |
| Ошибка 500 | traceback с кодом | короткая страница «Server Error» |
| Static files | раздаёт `runserver` | нужен `collectstatic` и WhiteNoise |
| Media files (`/media/...`) | раздаёт `static()` из Lesson 15 | **не раздаются**, нужен веб-сервер |
| `ALLOWED_HOSTS` | пустой список разрешает `localhost` | нужно заполнить обязательно |

## Шаг 4. ALLOWED_HOSTS

Браузер в каждом запросе сообщает, какой сайт он открывает, - заголовок `Host`. Например, `Host: shop.example.com`. `ALLOWED_HOSTS` - список адресов, на которые сайт согласен отвечать. На запрос с другим `Host` Django ответит `400 Bad Request`. Это защита от атак с подменой заголовка `Host`.

В `settings.py`:

```python
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',')
    if host.strip()
]
```

Переменная содержит адреса через запятую. Код делит строку по запятым, убирает пробелы и выбрасывает пустые части:

| `DJANGO_ALLOWED_HOSTS` | `ALLOWED_HOSTS` |
|------------------------|-----------------|
| `127.0.0.1,localhost` | `['127.0.0.1', 'localhost']` |
| `shop.example.com` | `['shop.example.com']` |
| не задана | `[]` |

На настоящем сервере здесь будет домен сайта.

## Шаг 5. STATIC_ROOT и collectstatic

Static files лежат в разных местах: CSS магазина в `shop/static/`, стили Admin - внутри пакета Django, стили browsable API - внутри пакета DRF. При разработке `runserver` сам находит их во всех этих папках. В production это слишком медленно, поэтому все static files заранее собирают в **одну** папку.

В `settings.py`:

```python
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
```

- `STATIC_URL` - адрес в браузере (`/static/...`), был с Lesson 04;
- `STATIC_ROOT` - папка на диске, куда собираются все static files.

Команда:

```bash
python manage.py collectstatic
```

Django скопирует файлы всех приложений в `staticfiles/`. Для нашего проекта это около 160 файлов: CSS и логотип магазина, файлы Admin и DRF.

- Папка `staticfiles/` создаётся командой, её не нужно коммитить. Она указана в `.gitignore`.
- После изменения CSS команду нужно выполнить ещё раз, иначе production покажет старую версию.
- Не путайте: `shop/static/` - исходные файлы, которые вы пишете. `staticfiles/` - собранная копия, которую не нужно редактировать вручную.

## Шаг 6. WhiteNoise

Собрать файлы мало, их кто-то должен отдавать браузеру. При `DEBUG=False` `runserver` этого не делает, а Waitress и Gunicorn не умеют вовсе: они запускают только Django-приложение. WhiteNoise подключается одной строкой в `MIDDLEWARE`:

```python
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    ...
]
```

**Middleware** - код, через который проходит каждый запрос до view. WhiteNoise смотрит на адрес: если это `/static/...`, сразу отдаёт файл из `staticfiles/`, и запрос не доходит до views. Документация WhiteNoise требует ставить его **сразу после** `SecurityMiddleware`.

При `DEBUG=True` WhiteNoise не мешает: static files, как и раньше, отдаёт `runserver`.

**Media files WhiteNoise не отдаёт.** Он рассчитан на файлы, которые известны заранее, при запуске. Картинки товаров загружают пользователи во время работы сайта, поэтому в production их отдаёт веб-сервер (nginx) или облачное хранилище. Это отдельная тема, поэтому в локальном production-режиме картинки товаров из Lesson 15 показываться не будут. Это ожидаемо.

## Шаг 7. WSGI-сервер вместо runserver

Документация Django прямо говорит про `runserver`: не используйте его в production, он не проходил проверку безопасности и производительности.

**WSGI** - стандарт, по которому Python-сервер общается с веб-приложением. Файл `django_shop/wsgi.py` есть в проекте с Lesson 00:

```python
application = get_wsgi_application()
```

Переменная `application` - это и есть весь магазин в виде, понятном любому WSGI-серверу. До сих пор она нам не была нужна.

**Waitress** запускается так (virtual environment должен быть активирован):

```bash
waitress-serve --listen=127.0.0.1:8000 django_shop.wsgi:application
```

- `--listen=127.0.0.1:8000` - адрес и порт, на которых сервер ждёт запросы;
- `django_shop.wsgi:application` - «из модуля `django_shop/wsgi.py` взять переменную `application`».

**Gunicorn** - самый популярный WSGI-сервер для Django на Linux. На сервере с Linux вместо Waitress можно использовать его:

```bash
pip install gunicorn
gunicorn django_shop.wsgi:application --bind 127.0.0.1:8000
```

На Windows Gunicorn не запускается: он использует возможности, которые есть только в Linux и macOS. Код Django для обоих серверов одинаковый, меняется только команда запуска.

## Шаг 8. check --deploy

Django умеет сам проверить настройки на типичные ошибки production:

```bash
python manage.py check --deploy
```

Если в `.env` стоит `DJANGO_DEBUG=True`, команда напомнит, что `DEBUG` нельзя включать в production. С `DJANGO_DEBUG=False` и новым ключом останутся четыре предупреждения:

| Код | О чём |
|-----|-------|
| `security.W004` | не настроен HSTS |
| `security.W008` | нет перенаправления с HTTP на HTTPS |
| `security.W012` | session cookie не помечен как «только HTTPS» |
| `security.W016` | CSRF cookie не помечен как «только HTTPS» |

Все четыре - про **HTTPS**. Локально на `http://127.0.0.1` HTTPS нет, и если включить эти настройки, вход на сайт перестанет работать. Их включают на сервере, когда у сайта появляется домен и HTTPS-сертификат. Пример - в блоке «Дополнительно».

Если команда пишет про `SECRET_KEY` (`security.W009`), значит, в `.env` остался короткий ключ из образца. Создайте новый, как в разделе «Запуск».

## Шаг 9. Production-режим на своём компьютере

1. В `.env` поменяйте `DJANGO_DEBUG=True` на `DJANGO_DEBUG=False`.
2. Соберите static files:

   ```bash
   python manage.py collectstatic
   ```

3. Запустите Waitress:

   ```bash
   waitress-serve --listen=127.0.0.1:8000 django_shop.wsgi:application
   ```

4. Откройте `http://127.0.0.1:8000/`.

Что вы увидите:

- сайт работает, CSS на месте - его отдаёт WhiteNoise;
- Admin и browsable API тоже со стилями;
- `/products/999/` показывает короткую страницу «Not Found» без списка URL;
- картинки товаров не показываются - media files в production отдаёт веб-сервер (шаг 6).

Чтобы вернуться к разработке, остановите Waitress (`Ctrl+C`), верните `DJANGO_DEBUG=True` и запускайте `runserver`, как раньше.

## Обзор: как сайт запускают на настоящем сервере

Это не пошаговая инструкция для конкретного хостинга, а общий порядок действий на Linux-сервере. Он показывает, как изученные настройки складываются вместе:

1. `git clone` репозитория на сервер.
2. Создать virtual environment и выполнить `pip install -r requirements.txt` (плюс `gunicorn`).
3. Создать `.env`: новый `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, домен в `DJANGO_ALLOWED_HOSTS`.
4. `python manage.py migrate`.
5. `python manage.py collectstatic`.
6. `python manage.py createsuperuser`.
7. Запустить Gunicorn как службу, которая сама перезапускается после перезагрузки сервера.
8. Поставить перед Gunicorn веб-сервер (обычно nginx): он принимает HTTPS и отдаёт `/media/`.
9. Включить HTTPS-настройки из блока «Дополнительно» и снова выполнить `check --deploy`.

SQLite подходит для учебного проекта и небольших сайтов. Для сайтов с большой нагрузкой обычно переходят на PostgreSQL - это следующий шаг после курса.

## Дополнительно

Этот блок не обязателен для выполнения урока.

**HTTPS-настройки.** Когда у сайта есть домен и HTTPS, в `settings.py` добавляют:

```python
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 3600
CSRF_TRUSTED_ORIGINS = ['https://shop.example.com']
```

Обычно их тоже включают через переменные окружения, чтобы локальная разработка по HTTP продолжала работать. С `SECURE_HSTS_SECONDS` начинают с небольшого значения: браузеры запоминают эту настройку надолго.

**Переменные без `.env`.** На сервере переменные окружения часто задают не файлом, а настройками хостинга или службы. Код при этом не меняется: `os.environ.get(...)` читает переменную независимо от того, откуда она пришла.

**Кеширование static files.** WhiteNoise умеет добавлять к именам файлов хеш (`style.4f2a1b.css`) и сжимать их. Тогда браузер может хранить CSS очень долго и сразу получит новую версию после изменения. Это включается настройкой `STORAGES` с `CompressedManifestStaticFilesStorage`.

## Проверка

| Действие | Ожидание |
|----------|----------|
| запуск без файла `.env` | `ImproperlyConfigured: Не задан DJANGO_SECRET_KEY...` |
| `.env` с `DJANGO_DEBUG=True`, `runserver` | сайт работает как в Lesson 16 |
| `python manage.py collectstatic` | папка `staticfiles/` с файлами |
| `DJANGO_DEBUG=False`, `waitress-serve` | сайт работает, CSS на месте |
| `/products/999/` при `DEBUG=False` | короткая страница «Not Found» |
| `/admin/` при `DEBUG=False` | Admin со стилями |
| `check --deploy` при `DEBUG=False` | только 4 предупреждения про HTTPS |
| `git status` | `.env` и `staticfiles/` не показываются |

## Тесты

```bash
python manage.py test
```

Для тестов тоже нужен файл `.env`: без `DJANGO_SECRET_KEY` Django не загрузит настройки.

Если вы ещё не выполняли `collectstatic`, во время тестов появится предупреждение `UserWarning: No directory at: ...staticfiles`. Это WhiteNoise сообщает, что папки `staticfiles/` пока нет. На результат тестов оно не влияет, а после `python manage.py collectstatic` исчезнет.

Django всегда запускает тесты с `DEBUG=False`, то есть почти как в production. Новый класс `ProductionSettingsTests` проверяет:

- `SECRET_KEY` задан и это не старый публичный ключ из прошлых уроков;
- запрос с чужим заголовком `Host` получает `400`;
- страница 404 не показывает отладочную информацию;
- WhiteNoise стоит сразу после `SecurityMiddleware`;
- `STATIC_ROOT` указывает на папку `staticfiles`.

Все тесты из Lessons 12-16 сохранены как регрессионные проверки.

## Проверь себя

1. Почему `SECRET_KEY` из публичного репозитория нельзя использовать в production, даже если удалить его из `settings.py`?
2. Почему у `DEBUG` безопасное значение по умолчанию - `False`, а не `True`?
3. Что делает `collectstatic` и зачем нужна папка `STATIC_ROOT`?
4. Почему WhiteNoise отдаёт static files, но не media files?
5. Чем Waitress или Gunicorn отличаются от `runserver`?

## Итог урока

Проект готов к production: секреты в `.env`, `DEBUG` и `ALLOWED_HOSTS` из окружения, static files собираются `collectstatic` и отдаются WhiteNoise, сайт запускает WSGI-сервер Waitress.

## Домашнее задание

1. Создайте шаблон `shop/templates/404.html`, который наследует `shop/base.html` и показывает понятное сообщение и ссылку на главную. Проверьте его при `DJANGO_DEBUG=False`: при `True` Django покажет свою отладочную страницу.
2. Вынесите в `.env` настройку часового пояса: переменная `DJANGO_TIME_ZONE` со значением по умолчанию `'Europe/Moscow'`. Добавьте её в `.env.example`.

## После этого урока

Вы должны уметь:

- объяснить разницу между development и production;
- хранить секреты в переменных окружения и `.env`, а не в коде;
- безопасно настроить `DEBUG` и `ALLOWED_HOSTS`;
- собрать static files через `collectstatic` и отдавать их через WhiteNoise;
- запустить Django через WSGI-сервер;
- проверить настройки командой `check --deploy` и понять её предупреждения.

## Курс завершён

Вы прошли путь от пустого проекта с ракетой Django до интернет-магазина с каталогом, заказами, API и production-настройками. Что можно изучать дальше:

- **PostgreSQL** - production-база данных вместо SQLite;
- **nginx и HTTPS** - веб-сервер перед Gunicorn, раздача media files, сертификаты;
- **Docker** - одинаковое окружение на компьютере и сервере;
- **class-based views** - `ListView`, `DetailView` и другие встроенные классы вместо функций;
- **email** - отправка писем о заказе и сброс пароля;
- **Celery и Redis** - фоновые задачи, например отправка писем без ожидания.

Изучайте их по одной, как в этом курсе: одна тема - один шаг.

## Предыдущий урок

[Lesson 16 - REST API](../16-rest-api/README.md)
