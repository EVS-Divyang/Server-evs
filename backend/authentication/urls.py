from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView,TokenRefreshView
from .views import ProtectedView


urlpatterns=[
    
    path('login',TokenObtainPairView.as_view()),
    path('login/refresh',TokenRefreshView.as_view()),
    path('check',ProtectedView.as_view())
]