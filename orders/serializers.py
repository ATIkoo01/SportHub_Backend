
from rest_framework import serializers

from .models import Cart, CartItem, Order, OrderItem


class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source="product.name")
    product_price = serializers.ReadOnlyField(source="product.price")
    product_image = serializers.ReadOnlyField(source="product.image_url")
    shop_name = serializers.ReadOnlyField(source="product.shop.name")
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_price",
            "product_image",
            "shop_name",
            "quantity",
            "subtotal",
        ]
        read_only_fields = ["id"]

    def get_subtotal(self, obj):
        return obj.product.price * obj.quantity


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["id", "items", "total_price", "created_at", "updated_at"]

    def get_total_price(self, obj):
        return sum(
            item.product.price * item.quantity
            for item in obj.items.select_related("product")
        )


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source="product.name")
    shop_name = serializers.ReadOnlyField(source="shop.name")

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "product_name",
            "shop",
            "shop_name",
            "quantity",
            "price",
            "status",
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "total_price",
            "status",
            "shipping_address",
            "created_at",
            "items",
        ]


class CheckoutSerializer(serializers.Serializer):
    shipping_address = serializers.CharField()



class SellerOrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source="product.name")
    shop_name = serializers.ReadOnlyField(source="shop.name")
    order_id = serializers.ReadOnlyField(source="order.id")
    shipping_address = serializers.ReadOnlyField(
        source="order.shipping_address"
    )

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "order_id",
            "product",
            "product_name",
            "shop",
            "shop_name",
            "quantity",
            "price",
            "status",
            "shipping_address",
        ]
        read_only_fields = [
            "id",
            "order_id",
            "product",
            "product_name",
            "shop",
            "shop_name",
            "quantity",
            "price",
            "shipping_address",
        ]