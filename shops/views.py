from django.db.models import Q
from rest_framework import permissions, viewsets

from .models import Shop
from .serializers import ShopSerializer


class IsSellerOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True

        return (
            request.user.is_authenticated
            and request.user.role == "seller"
        )

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        return obj.seller == request.user


class ShopViewSet(viewsets.ModelViewSet):
    serializer_class = ShopSerializer
    permission_classes = [IsSellerOrReadOnly]

    def get_queryset(self):
        user = self.request.user

        if user.is_authenticated and user.role == "seller":
            return Shop.objects.filter(
                Q(is_active=True) | Q(seller=user)
            ).distinct()

        return Shop.objects.filter(is_active=True)

    def perform_create(self, serializer):
        serializer.save(seller=self.request.user)