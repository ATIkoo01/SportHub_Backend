
from django.shortcuts import get_object_or_404
from django.db import transaction
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Cart, CartItem, Order, OrderItem
from .serializers import (
    CartSerializer,
    CartItemSerializer,
    OrderSerializer,
    CheckoutSerializer,
    SellerOrderItemSerializer,
)
from products.models import Product


class CartViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CartSerializer

    def get_cart(self):
        cart, created = Cart.objects.get_or_create(
            user=self.request.user
        )
        return cart

    def list(self, request):
        cart = self.get_cart()
        serializer = self.get_serializer(cart)
        return Response(serializer.data)

    @action(detail=False, methods=["post"])
    def add_item(self, request):
        product_id = request.data.get("product")
        quantity = request.data.get("quantity", 1)

        try:
            quantity = int(quantity)
            if quantity < 1:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"error": "Количество должно быть положительным числом."},
                status=status.HTTP_400_BAD_REQUEST
            )

        product = get_object_or_404(
            Product,
            id=product_id,
            is_active=True
        )

        if quantity > product.stock:
            return Response(
                {"error": "Недостаточно товара на складе."},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart = self.get_cart()

        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={"quantity": quantity}
        )

        if not created:
            new_quantity = item.quantity + quantity

            if new_quantity > product.stock:
                return Response(
                    {"error": "Недостаточно товара на складе."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            item.quantity = new_quantity
            item.save()

        return Response(
            CartItemSerializer(item).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    @action(
        detail=False,
        methods=["patch", "delete"],
        url_path=r"items/(?P<item_id>[^/.]+)"
    )
    def manage_item(self, request, item_id=None):
        cart = self.get_cart()

        item = get_object_or_404(
            CartItem,
            id=item_id,
            cart=cart
        )

        if request.method == "DELETE":
            item.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        try:
            quantity = int(request.data.get("quantity"))
            if quantity < 1:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"error": "Количество должно быть положительным числом."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if quantity > item.product.stock:
            return Response(
                {"error": "Недостаточно товара на складе."},
                status=status.HTTP_400_BAD_REQUEST
            )

        item.quantity = quantity
        item.save()

        return Response(CartItemSerializer(item).data)

    @action(detail=False, methods=["delete"])
    def clear(self, request):
        cart = self.get_cart()
        cart.items.all().delete()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["post"])
    def checkout(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            cart = Cart.objects.select_for_update().filter(
                user=request.user
            ).first()

            if not cart:
                return Response(
                    {"error": "Корзина пуста."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            cart_items = list(
                cart.items.select_related(
                    "product",
                    "product__shop"
                )
            )

            if not cart_items:
                return Response(
                    {"error": "Корзина пуста."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            product_ids = [item.product_id for item in cart_items]

            locked_products = {
                product.id: product
                for product in Product.objects.select_for_update().filter(
                    id__in=product_ids
                )
            }

            total_price = 0

            for item in cart_items:
                product = locked_products.get(item.product_id)

                if (
                    product is None
                    or not product.is_active
                    or product.stock < item.quantity
                ):
                    return Response(
                        {
                            "error": (
                                f"Недостаточно товара "
                                f"{item.product.name} на складе."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                total_price += product.price * item.quantity

            order = Order.objects.create(
                user=request.user,
                total_price=total_price,
                shipping_address=serializer.validated_data[
                    "shipping_address"
                ]
            )

            order_items = []

            for item in cart_items:
                product = locked_products[item.product_id]

                order_items.append(
                    OrderItem(
                        order=order,
                        product=product,
                        shop=product.shop,
                        quantity=item.quantity,
                        price=product.price
                    )
                )

                product.stock -= item.quantity
                product.save(update_fields=["stock"])

            OrderItem.objects.bulk_create(order_items)

            cart.items.all().delete()

        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED
        )


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Order.objects
            .filter(user=self.request.user)
            .prefetch_related("items__product", "items__shop")
            .order_by("-created_at")
        )


class SellerOrderItemViewSet(viewsets.ModelViewSet):
    serializer_class = SellerOrderItemSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user

        if user.role != "seller":
            return OrderItem.objects.none()

        return (
            OrderItem.objects
            .filter(shop__seller=user)
            .select_related(
                "order",
                "product",
                "shop"
            )
            .order_by("-order__created_at")
        )

    def partial_update(self, request, *args, **kwargs):
        item = self.get_object()

        new_status = request.data.get("status")

        allowed_statuses = [
            OrderItem.Status.PENDING,
            OrderItem.Status.CONFIRMED,
            OrderItem.Status.SHIPPED,
            OrderItem.Status.DELIVERED,
            OrderItem.Status.CANCELLED,
        ]

        if new_status not in allowed_statuses:
            return Response(
                {"error": "Недопустимый статус заказа."},
                status=status.HTTP_400_BAD_REQUEST
            )

        allowed_transitions = {
            OrderItem.Status.PENDING: [
                OrderItem.Status.CONFIRMED,
                OrderItem.Status.CANCELLED,
            ],
            OrderItem.Status.CONFIRMED: [
                OrderItem.Status.SHIPPED,
                OrderItem.Status.CANCELLED,
            ],
            OrderItem.Status.SHIPPED: [
                OrderItem.Status.DELIVERED,
            ],
            OrderItem.Status.DELIVERED: [],
            OrderItem.Status.CANCELLED: [],
        }

        if new_status not in allowed_transitions[item.status]:
            return Response(
                {"error": "Нельзя изменить статус на выбранный."},
                status=status.HTTP_400_BAD_REQUEST
            )

        item.status = new_status
        item.save(update_fields=["status"])

        return Response(self.get_serializer(item).data)