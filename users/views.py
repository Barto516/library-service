from django.contrib.auth import get_user_model
from rest_framework import generics
from rest_framework.permissions import AllowAny

from users.serializers import UserSerializer

User = get_user_model()


class CreateUserView(generics.CreateAPIView):
    """Register a new user."""

    serializer_class = UserSerializer
    authentication_classes = ()
    permission_classes = (AllowAny,)


class ManageUserView(generics.RetrieveUpdateAPIView):
    """Show or update the profile of the logged-in user."""

    serializer_class = UserSerializer

    def get_object(self) -> User:
        return self.request.user
