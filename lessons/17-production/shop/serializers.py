from rest_framework import serializers

from shop.models import Category, Product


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
        # Загрузка файлов через API - отдельная тема. Картинку добавляют на сайте
        # или в Admin, а API только отдаёт её адрес.
        read_only_fields = ['image']
