from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.exceptions import PermissionDenied

from .models import Review
from .serializers import ReviewSerializer


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        user = self.request.user

        if user.is_staff:
            return Review.objects.select_related(
                "user", "product"
            ).all()

        if user.is_authenticated:
            return Review.objects.select_related(
                "user", "product"
            ).filter(is_approved=True) | Review.objects.select_related(
                "user", "product"
            ).filter(user=user)

        return Review.objects.select_related(
            "user", "product"
        ).filter(is_approved=True)

    def perform_create(self, serializer):
        user = self.request.user

        if user.role != "buyer":
            raise PermissionDenied(
                "Только покупатели могут оставлять отзывы."
            )

        serializer.save(user=user)

    def perform_update(self, serializer):
        review = self.get_object()

        if not self.request.user.is_staff and review.user != self.request.user:
            raise PermissionDenied(
                "Вы можете изменять только собственные отзывы."
            )

        if self.request.user.is_staff:
            serializer.save()
        else:
            serializer.save(is_approved=False)

    def perform_destroy(self, instance):
        if not self.request.user.is_staff and instance.user != self.request.user:
            raise PermissionDenied(
                "Вы можете удалять только собственные отзывы."
            )

        instance.delete()
