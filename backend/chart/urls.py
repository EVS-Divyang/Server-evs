from django.urls import path
from .views import ChartLogic

urlpatterns = [
    
    path("",ChartLogic.as_view()),

    
]
