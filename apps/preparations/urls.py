from django.urls import path
from . import views
app_name = "preparations"
urlpatterns = [path("alta/", views.preparation_create, name="create"), path("<uuid:preparation_id>/", views.preparation_detail, name="detail")]
