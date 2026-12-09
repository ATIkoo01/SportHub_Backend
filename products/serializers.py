from rest_framework import serializers
from .models import Category, Brand, Product


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description"]


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ["id", "name"]


class ProductSerializer(serializers.ModelSerializer):
    shop_name = serializers.ReadOnlyField(source="shop.name")
    category_name = serializers.ReadOnlyField(source="category.name")
    brand_name = serializers.ReadOnlyField(source="brand.name")

    class Meta:
        model = Product
        fields = [
            "id",
            "shop",
            "shop_name",
            "category",
            "category_name",
            "brand",
            "brand_name",
            "name",
            "description",
            "price",
            "stock",
            "size",
            "image_url",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "shop",
            "shop_name",
            "category_name",
            "brand_name",
            "is_active",
            "created_at",
            "updated_at",
        ]