from rest_framework import routers

from borrowings.views import BorrowingViewSet

router = routers.SimpleRouter()
router.register("", BorrowingViewSet)

urlpatterns = router.urls

app_name = "borrowings"
