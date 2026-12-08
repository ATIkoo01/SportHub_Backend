from rest_framework import serializers
from .models import Shop


class ShopSerializer(serializers.ModelSerializer):
    seller = serializers.ReadOnlyField(source="seller.username")

    class Meta:
        model = Shop
        fields = [
            "id",
            "seller",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "seller",
            "is_active",
            "created_at",
            "updated_at",
        ]