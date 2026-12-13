
from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "product",
        "rating",
        "is_approved",
        "created_at",
    )

    list_filter = ("is_approved", "rating", "created_at")
    search_fields = ("user__username", "product__name", "comment")
    list_editable = ("is_approved",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)

    actions = ["approve_reviews", "reject_reviews"]

    @admin.action(description="Одобрить выбранные отзывы")
    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)

    @admin.action(description="Скрыть выбранные отзывы")
    def reject_reviews(self, request, queryset):
        queryset.update(is_approved=False)

