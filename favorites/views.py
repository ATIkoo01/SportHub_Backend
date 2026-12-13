
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from .models import Favorite
from .serializers import FavoriteSerializer


class FavoriteViewSet(viewsets.ModelViewSet):
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]

    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        user = self.request.user

        if user.role != "buyer":
            return Favorite.objects.none()

        return Favorite.objects.select_related(
            "product", "product__shop"
        ).filter(user=user)

    def perform_create(self, serializer):
        user = self.request.user

        if user.role != "buyer":
            raise PermissionDenied(
                "Только покупатели могут добавлять товары в избранное."
            )

        serializer.save(user=user)

    def perform_update(self, serializer):
        raise PermissionDenied(
            "Избранный товар нельзя редактировать. Можно только удалить."
        )
