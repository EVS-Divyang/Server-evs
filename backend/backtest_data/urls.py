from django.urls import path
from .views import IndexTableAPIView,IndexSnapshotAPIView
urlpatterns = [
    
    path("table/",IndexTableAPIView.as_view()),
    path("snapshot/",IndexSnapshotAPIView.as_view()),
]
    