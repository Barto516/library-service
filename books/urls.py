from rest_framework import routers

from books.views import BookViewSet

router = routers.SimpleRouter()
router.register("", BookViewSet)

urlpatterns = router.urls

app_name = "books"
