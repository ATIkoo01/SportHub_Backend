from rest_framework.routers import DefaultRouter

from .views import (
    CartViewSet,
    OrderViewSet,
    SellerOrderItemViewSet,
)

router = DefaultRouter()

router.register("cart", CartViewSet, basename="cart")
router.register("orders", OrderViewSet, basename="orders")
router.register(
    "seller/orders",
    SellerOrderItemViewSet,
    basename="seller-orders"
)

urlpatterns = router.urls