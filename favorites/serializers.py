
from rest_framework import serializers
from .models import Favorite


class FavoriteSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source="product.name")
    product_price = serializers.ReadOnlyField(source="product.price")
    product_image = serializers.ReadOnlyField(source="product.image_url")
    shop_name = serializers.ReadOnlyField(source="product.shop.name")

    class Meta:
        model = Favorite
        fields = [
            "id",
            "product",
            "product_name",
            "product_price",
            "product_image",
            "shop_name",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_product(self, value):
        request = self.context.get("request")

        if request and Favorite.objects.filter(
            user=request.user,
            product=value
        ).exists():
            raise serializers.ValidationError(
                "Этот товар уже находится в избранном."
            )

        return value
