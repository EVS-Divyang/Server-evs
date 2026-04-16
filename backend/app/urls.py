from django.urls import path
from .views import StrategyParamsAPIView,stream_logs,DerivativesParam,ReportAPIView

urlpatterns = [
    
    path("dashboard/sections/equity/<slug:section>",StrategyParamsAPIView.as_view()),
    path("dashboard/clicked-parameters/equity",StrategyParamsAPIView.as_view()),
    path("dashboard/stream-logs/<str:job_id>",stream_logs),
    
    path("dashboard/sections/derivatives/<slug:section>",DerivativesParam.as_view()),
    path("dashboard/clicked-parameters/derivatives",DerivativesParam.as_view()),
    path("api/report/<str:job_id>",ReportAPIView.as_view())
    
]
