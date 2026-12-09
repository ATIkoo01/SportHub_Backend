from django.db.models import Q
from rest_framework import permissions, viewsets, filters

from .models import Category, Brand, Product
from .serializers import (
    CategorySerializer,
    BrandSerializer,
    ProductSerializer,
)


class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True

        return (
            request.user.is_authenticated
            and request.user.is_staff
        )


class IsSellerOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True

        return (
            request.user.is_authenticated
            and (
                request.user.role == "seller"
                or request.user.is_staff
            )
        )

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        if request.user.is_staff:
            return True

        return obj.shop.seller == request.user


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]


class BrandViewSet(viewsets.ModelViewSet):
    queryset = Brand.objects.all()
    serializer_class = BrandSerializer
    permission_classes = [IsAdminOrReadOnly]


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsSellerOrReadOnly]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = ["name", "description"]
    ordering_fields = ["price", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        user = self.request.user

        queryset = Product.objects.select_related(
            "shop",
            "category",
            "brand",
        )

        if user.is_authenticated and user.is_staff:
            pass
        elif user.is_authenticated and user.role == "seller":
            queryset = queryset.filter(
                Q(is_active=True) | Q(shop__seller=user)
            )
        else:
            queryset = queryset.filter(is_active=True)

        params = self.request.query_params

        if params.get("category"):
            queryset = queryset.filter(
                category_id=params["category"]
            )

        if params.get("brand"):
            queryset = queryset.filter(
                brand_id=params["brand"]
            )

        if params.get("min_price"):
            queryset = queryset.filter(
                price__gte=params["min_price"]
            )

        if params.get("max_price"):
            queryset = queryset.filter(
                price__lte=params["max_price"]
            )

        if params.get("size"):
            queryset = queryset.filter(
                size__iexact=params["size"]
            )

        return queryset

    def perform_create(self, serializer):
        shop = self.request.user.shop
        serializer.save(shop=shop)