from django.urls import path

from . import views

app_name = "replenishment"
urlpatterns = [
    path("<int:organization_id>/", views.overview, name="overview"),
    path("<int:organization_id>/solicitudes/<int:pk>/", views.decide_request, name="decide_request"),
    path("<int:organization_id>/alertas/<int:pk>/", views.decide_alert, name="decide_alert"),
]
