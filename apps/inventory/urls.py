from django.urls import path
from . import views
app_name = "inventory"
urlpatterns = [
    path("organizaciones/<int:organization_id>/movimientos/", views.movement_report, name="movement_report"),
    path("organizaciones/<int:organization_id>/stock-bajo/", views.low_stock_report, name="low_stock_report"),\n    path("organizaciones/<int:organization_id>/indicador/", views.inventory_indicator, name="inventory_indicator"),
]
