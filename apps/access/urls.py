from django.urls import path
from . import views

app_name = "access"
urlpatterns = [path("prueba/", views.protected_test, name="protected_test")]

