from django.urls import path

from .views import material_list

app_name = "catalog"
urlpatterns = [path("", material_list, name="material_list")]
