from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import DocumentUploadView, SearchView

urlpatterns = [
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("documents/upload/", DocumentUploadView.as_view(), name="document-upload"),
    path("search/", SearchView.as_view(), name="search"),
]