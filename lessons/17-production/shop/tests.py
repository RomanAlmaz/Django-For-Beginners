import shutil
import tempfile
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from shop.cart import (
    MAX_CART_QUANTITY,
    add_to_cart,
    get_cart_item_count,
    is_product_in_cart,
    remove_from_cart,
    update_cart_item,
)
from shop.models import Category, Order, OrderItem, Product, Profile
from shop.orders import create_order_from_cart
from shop.views import PRODUCTS_PER_PAGE


class HomePageTests(TestCase):
    def test_home_page(self):
        response = Client().get(reverse('home'))
        self.assertEqual(response.status_code, 200)


class ProductionSettingsTests(TestCase):
    def test_secret_key_is_not_the_old_public_key(self):
        # Старый ключ из Lessons 00-16 лежит в публичном репозитории.
        self.assertTrue(settings.SECRET_KEY)
        self.assertFalse(settings.SECRET_KEY.startswith('django-insecure-8u-vgr'))

    def test_unknown_host_is_rejected(self):
        with self.assertLogs('django.security.DisallowedHost', 'ERROR'):
            response = self.client.get(reverse('home'), HTTP_HOST='evil.example.com')
        self.assertEqual(response.status_code, 400)

    def test_404_page_does_not_show_debug_details(self):
        # Тесты Django всегда запускаются с DEBUG=False, как в production.
        response = self.client.get(reverse('product_detail', kwargs={'pk': 999}))
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(response, 'DEBUG = True', status_code=404)
        self.assertNotContains(response, 'Traceback', status_code=404)

    def test_whitenoise_is_right_after_security_middleware(self):
        security_index = settings.MIDDLEWARE.index(
            'django.middleware.security.SecurityMiddleware'
        )
        self.assertEqual(
            settings.MIDDLEWARE[security_index + 1],
            'whitenoise.middleware.WhiteNoiseMiddleware',
        )

    def test_static_root_is_configured(self):
        self.assertEqual(settings.STATIC_ROOT, settings.BASE_DIR / 'staticfiles')


class ProductPaginationTests(TestCase):
    def setUp(self):
        # 9 товаров при 4 на странице: 4 + 4 + 1, всего 3 страницы.
        for number in range(1, 10):
            Product.objects.create(name=f'Товар {number:02}', price=Decimal('10.00'))
        self.url = reverse('products')

    def test_first_page_shows_only_per_page_products(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        page_obj = response.context['page_obj']
        self.assertEqual(page_obj.number, 1)
        self.assertEqual(len(page_obj), PRODUCTS_PER_PAGE)
        self.assertContains(response, 'Товар 01')
        self.assertNotContains(response, 'Товар 05')

    def test_second_page_shows_next_products(self):
        response = self.client.get(self.url, {'page': 2})
        page_obj = response.context['page_obj']
        self.assertEqual(page_obj.number, 2)
        self.assertContains(response, 'Товар 05')
        self.assertNotContains(response, 'Товар 01')

    def test_last_page_shows_remaining_products(self):
        response = self.client.get(self.url, {'page': 3})
        page_obj = response.context['page_obj']
        self.assertEqual(page_obj.paginator.num_pages, 3)
        self.assertEqual(len(page_obj), 1)
        self.assertContains(response, 'Товар 09')

    def test_invalid_page_shows_first_page(self):
        response = self.client.get(self.url, {'page': 'abc'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 1)

    def test_out_of_range_page_shows_last_page(self):
        response = self.client.get(self.url, {'page': 999})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 3)

    def test_middle_page_has_previous_and_next_links(self):
        response = self.client.get(self.url, {'page': 2})
        self.assertContains(response, '?page=1')
        self.assertContains(response, '?page=3')
        self.assertContains(response, 'Страница 2 из 3')

    def test_no_pagination_when_products_fit_one_page(self):
        Product.objects.exclude(name__in=['Товар 01', 'Товар 02']).delete()
        response = self.client.get(self.url)
        self.assertContains(response, 'Товар 01')
        self.assertNotContains(response, 'class="pagination"')

    def test_empty_catalog_message(self):
        Product.objects.all().delete()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'В базе пока нет товаров.')


def make_test_image(name='photo.png'):
    buffer = BytesIO()
    Image.new('RGB', (10, 10), 'orange').save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


# Тесты не должны сохранять картинки в настоящую папку media/ урока.
TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProductImageTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.user = User.objects.create_user('seller', password='pass12345')
        self.client.login(username='seller', password='pass12345')

    def test_product_form_uses_multipart(self):
        response = self.client.get(reverse('product_create'))
        self.assertContains(response, 'enctype="multipart/form-data"')

    def test_create_product_with_image(self):
        response = self.client.post(reverse('product_create'), {
            'name': 'Кружка',
            'price': '9.99',
            'image': make_test_image(),
        })
        product = Product.objects.get(name='Кружка')
        self.assertRedirects(
            response,
            reverse('product_detail', kwargs={'pk': product.pk}),
        )
        self.assertTrue(product.image.name.startswith('products/'))
        self.assertTrue(product.image.storage.exists(product.image.name))

    def test_create_product_without_image(self):
        self.client.post(reverse('product_create'), {
            'name': 'Блокнот',
            'price': '4.99',
        })
        product = Product.objects.get(name='Блокнот')
        self.assertFalse(product.image)
        response = self.client.get(reverse('product_detail', kwargs={'pk': product.pk}))
        self.assertNotContains(response, 'class="product-image"')

    def test_fake_image_is_rejected(self):
        # Расширение .png не делает файл картинкой: Pillow проверяет содержимое.
        fake_image = SimpleUploadedFile('fake.png', b'not an image', content_type='image/png')
        response = self.client.post(reverse('product_create'), {
            'name': 'Подделка',
            'price': '1.00',
            'image': fake_image,
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors['image'])
        self.assertFalse(Product.objects.filter(name='Подделка').exists())

    def test_detail_and_list_show_image(self):
        product = Product.objects.create(
            name='Кружка',
            price=Decimal('9.99'),
            image=make_test_image(),
        )
        detail = self.client.get(reverse('product_detail', kwargs={'pk': product.pk}))
        self.assertContains(detail, product.image.url)
        products_page = self.client.get(reverse('products'))
        self.assertContains(products_page, product.image.url)

    def test_edit_without_new_file_keeps_image(self):
        product = Product.objects.create(
            name='Кружка',
            price=Decimal('9.99'),
            image=make_test_image(),
        )
        old_image_name = product.image.name
        self.client.post(reverse('product_update', kwargs={'pk': product.pk}), {
            'name': 'Большая кружка',
            'price': '12.99',
        })
        product.refresh_from_db()
        self.assertEqual(product.name, 'Большая кружка')
        self.assertEqual(product.image.name, old_image_name)

    def test_clear_checkbox_removes_image_from_product(self):
        product = Product.objects.create(
            name='Кружка',
            price=Decimal('9.99'),
            image=make_test_image(),
        )
        self.client.post(reverse('product_update', kwargs={'pk': product.pk}), {
            'name': 'Кружка',
            'price': '9.99',
            'image-clear': 'on',
        })
        product.refresh_from_db()
        self.assertFalse(product.image)


class CategoryApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        Category.objects.create(name='Книги', description='Про Django')
        self.url = reverse('api_category_list')

    def test_category_list_returns_json(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertEqual(response.json(), [
            {'id': Category.objects.get().pk, 'name': 'Книги', 'description': 'Про Django'},
        ])

    def test_category_list_is_read_only(self):
        response = self.client.post(self.url, {'name': 'Новая'}, format='json')
        self.assertEqual(response.status_code, 405)


class ProductApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user('apiuser', password='pass12345')
        self.category = Category.objects.create(name='Книги')
        self.product = Product.objects.create(
            name='Книга',
            price=Decimal('10.00'),
            category=self.category,
        )
        self.list_url = reverse('api-product-list')
        self.detail_url = reverse('api-product-detail', kwargs={'pk': self.product.pk})

    def test_api_root(self):
        response = self.client.get(reverse('api-root'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('products', response.json())

    def test_anonymous_can_list_products(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['name'], 'Книга')
        # DecimalField приходит строкой, чтобы не потерять точность.
        self.assertEqual(data[0]['price'], '10.00')
        self.assertEqual(data[0]['category'], self.category.pk)

    def test_anonymous_can_get_product_detail(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], self.product.pk)

    def test_missing_product_returns_404(self):
        response = self.client.get(reverse('api-product-detail', kwargs={'pk': 999}))
        self.assertEqual(response.status_code, 404)

    def test_image_is_absolute_url_or_null(self):
        response = self.client.get(self.detail_url)
        self.assertIsNone(response.json()['image'])

        self.product.image = 'products/mug.png'
        self.product.save()
        response = self.client.get(self.detail_url)
        self.assertEqual(
            response.json()['image'],
            'http://testserver/media/products/mug.png',
        )

    def test_anonymous_cannot_create_product(self):
        response = self.client.post(
            self.list_url,
            {'name': 'Чужой товар', 'price': '5.00'},
            format='json',
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Product.objects.filter(name='Чужой товар').exists())

    def test_authenticated_user_can_create_product(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.list_url,
            {'name': 'Кружка', 'price': '9.99', 'category': self.category.pk},
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        product = Product.objects.get(name='Кружка')
        self.assertEqual(product.price, Decimal('9.99'))
        self.assertEqual(response.json()['id'], product.pk)

    def test_invalid_price_returns_400(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            self.list_url,
            {'name': 'Бесплатно', 'price': '0'},
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('price', response.json())
        self.assertFalse(Product.objects.filter(name='Бесплатно').exists())

    def test_image_cannot_be_set_through_api(self):
        self.client.force_authenticate(user=self.user)
        self.client.patch(
            self.detail_url,
            {'image': 'products/hack.png'},
            format='json',
        )
        self.product.refresh_from_db()
        self.assertFalse(self.product.image)

    def test_authenticated_user_can_update_product(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.patch(self.detail_url, {'price': '12.50'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, Decimal('12.50'))
        self.assertEqual(self.product.name, 'Книга')

    def test_anonymous_cannot_delete_product(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_authenticated_user_can_delete_product(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())

    def test_cannot_delete_product_that_is_in_an_order(self):
        order = Order.objects.create(user=self.user, total=Decimal('10.00'))
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            price=self.product.price,
            quantity=1,
        )
        self.client.force_authenticate(user=self.user)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, 400)
        self.assertIn('detail', response.json())
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_session_login_from_site_works_for_api(self):
        self.client.login(username='apiuser', password='pass12345')
        response = self.client.patch(self.detail_url, {'name': 'Новая книга'}, format='json')
        self.assertEqual(response.status_code, 200)


class CartLogicTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(name='Книга', price=Decimal('10.00'))
        self.client = Client()

    def test_add_and_count(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, 2)
        session.save()
        self.assertEqual(get_cart_item_count(self.client.session), 2)

    def test_update_and_remove(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, 2)
        update_cart_item(session, self.product.pk, 5)
        session.save()
        self.assertEqual(get_cart_item_count(self.client.session), 5)
        remove_from_cart(session, self.product.pk)
        session.save()
        self.assertEqual(get_cart_item_count(self.client.session), 0)

    def test_quantity_clamped_to_max(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, MAX_CART_QUANTITY + 50)
        session.save()
        self.assertEqual(get_cart_item_count(self.client.session), MAX_CART_QUANTITY)

    def test_invalid_quantity_defaults_to_one(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, -5)
        session.save()
        self.assertEqual(get_cart_item_count(self.client.session), 1)

    def test_invalid_product_key_is_removed(self):
        session = self.client.session
        session['cart'] = {str(self.product.pk): 2, 'abc': 1}
        session.save()
        response = self.client.get(reverse('cart'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(get_cart_item_count(self.client.session), 2)

    def test_update_zero_removes_item(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, 3)
        session.save()
        update_cart_item(session, self.product.pk, 0)
        session.save()
        self.assertEqual(get_cart_item_count(self.client.session), 0)

    def test_update_negative_removes_item(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, 3)
        session.save()
        update_cart_item(session, self.product.pk, -5)
        session.save()
        self.assertEqual(get_cart_item_count(self.client.session), 0)

    def test_deleted_product_removed_from_count(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, 3)
        session.save()
        self.product.delete()
        self.assertEqual(get_cart_item_count(self.client.session), 0)

    def test_is_product_in_cart(self):
        session = self.client.session
        self.assertFalse(is_product_in_cart(session, self.product.pk))
        add_to_cart(session, self.product.pk, 2)
        session.save()
        self.assertTrue(is_product_in_cart(self.client.session, self.product.pk))

    def test_cart_page_shows_total(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, 2)
        session.save()
        response = self.client.get(reverse('cart'))
        self.assertContains(response, 'Книга')
        self.assertContains(response, '20')

    def test_cart_add_requires_post(self):
        url = reverse('cart_add', kwargs={'pk': self.product.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)

    def test_cart_add_via_post(self):
        url = reverse('cart_add', kwargs={'pk': self.product.pk})
        response = self.client.post(url, {'quantity': 2})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(get_cart_item_count(self.client.session), 2)


class OrderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('buyer', password='pass12345')
        Profile.objects.create(user=self.user)
        self.other = User.objects.create_user('other', password='pass12345')
        Profile.objects.create(user=self.other)
        self.product = Product.objects.create(name='Книга', price=Decimal('10.00'))
        self.client = Client()
        self.client.login(username='buyer', password='pass12345')

    def _add_product_to_session(self, quantity=2):
        session = self.client.session
        add_to_cart(session, self.product.pk, quantity)
        session.save()

    def test_create_order_from_cart(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, 2)
        session.save()

        order = create_order_from_cart(self.user, session)
        session.save()

        self.assertIsNotNone(order)
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.total, Decimal('20.00'))
        self.assertEqual(order.status, Order.STATUS_NEW)
        self.assertEqual(order.items.count(), 1)
        item = order.items.get()
        self.assertEqual(item.product_name, 'Книга')
        self.assertEqual(item.price, Decimal('10.00'))
        self.assertEqual(item.quantity, 2)
        self.assertEqual(get_cart_item_count(self.client.session), 0)

    def test_order_item_keeps_price_snapshot(self):
        self.product.price = Decimal('100.00')
        self.product.save()

        session = self.client.session
        add_to_cart(session, self.product.pk, 1)
        session.save()

        order = create_order_from_cart(self.user, session)
        self.assertIsNotNone(order)

        self.product.price = Decimal('150.00')
        self.product.save()

        item = order.items.get()
        self.assertEqual(item.price, Decimal('100.00'))
        self.assertEqual(item.product_name, 'Книга')
        self.assertEqual(order.total, Decimal('100.00'))

    def test_create_order_from_empty_cart_returns_none(self):
        order = create_order_from_cart(self.user, self.client.session)
        self.assertIsNone(order)

    def test_large_valid_cart_total_fits_order_field(self):
        expensive_product = Product.objects.create(
            name='Дорогой товар',
            price=Decimal('99999999.99'),
        )
        session = self.client.session
        add_to_cart(session, expensive_product.pk, MAX_CART_QUANTITY)

        order = create_order_from_cart(self.user, session)

        self.assertEqual(order.total, Decimal('9899999999.01'))

    def test_order_error_keeps_cart_and_rolls_back_database(self):
        session = self.client.session
        add_to_cart(session, self.product.pk, 2)

        with patch(
            'shop.orders.OrderItem.objects.create',
            side_effect=RuntimeError('test error'),
        ):
            with self.assertRaises(RuntimeError):
                create_order_from_cart(self.user, session)

        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(get_cart_item_count(session), 2)

    def test_checkout_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('checkout'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_checkout_empty_cart_redirects(self):
        response = self.client.get(reverse('checkout'))
        self.assertRedirects(response, reverse('cart'))

    def test_checkout_post_empty_cart_redirects(self):
        response = self.client.post(reverse('checkout'))
        self.assertRedirects(response, reverse('cart'))
        self.assertEqual(Order.objects.count(), 0)

    def test_checkout_creates_order(self):
        self._add_product_to_session(3)
        response = self.client.post(reverse('checkout'))
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.total, Decimal('30.00'))
        self.assertEqual(get_cart_item_count(self.client.session), 0)
        self.assertRedirects(response, reverse('order_detail', kwargs={'pk': order.pk}))

    def test_order_detail_shows_items(self):
        self._add_product_to_session(2)
        self.client.post(reverse('checkout'))
        order = Order.objects.get(user=self.user)
        response = self.client.get(reverse('order_detail', kwargs={'pk': order.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Книга')
        self.assertContains(response, '20')

    def test_other_user_cannot_view_order(self):
        self._add_product_to_session(1)
        self.client.post(reverse('checkout'))
        order = Order.objects.get(user=self.user)

        self.client.logout()
        self.client.login(username='other', password='pass12345')
        response = self.client.get(reverse('order_detail', kwargs={'pk': order.pk}))
        self.assertEqual(response.status_code, 404)

    def test_order_list_shows_only_own_orders(self):
        self._add_product_to_session(1)
        self.client.post(reverse('checkout'))
        own_order = Order.objects.get(user=self.user)
        other_order = Order.objects.create(
            user=self.other,
            total=Decimal('15.00'),
        )

        response = self.client.get(reverse('order_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            reverse('order_detail', kwargs={'pk': own_order.pk}),
        )
        self.assertNotContains(
            response,
            reverse('order_detail', kwargs={'pk': other_order.pk}),
        )

    def test_cannot_delete_product_that_is_in_an_order(self):
        self._add_product_to_session(1)
        self.client.post(reverse('checkout'))

        url = reverse('product_delete', kwargs={'pk': self.product.pk})
        response = self.client.post(url)
        self.assertRedirects(
            response,
            reverse('product_detail', kwargs={'pk': self.product.pk}),
        )
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
        self.assertEqual(OrderItem.objects.count(), 1)

    def test_product_detail_hides_delete_link_when_in_order(self):
        delete_url = reverse('product_delete', kwargs={'pk': self.product.pk})
        detail_url = reverse('product_detail', kwargs={'pk': self.product.pk})
        before = self.client.get(detail_url)
        self.assertContains(before, delete_url)

        self._add_product_to_session(1)
        self.client.post(reverse('checkout'))

        after = self.client.get(detail_url)
        self.assertNotContains(after, delete_url)
