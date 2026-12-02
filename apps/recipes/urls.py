from django.urls import path

from . import views

app_name = "recipes"
urlpatterns = [
    path("", views.recipe_list, name="recipe_list"),
    path("alta/", views.recipe_create, name="recipe_create"),
    path("<int:recipe_id>/", views.recipe_detail, name="recipe_detail"),
    path("<int:recipe_id>/editar/", views.recipe_update, name="recipe_update"),
    path("<int:recipe_id>/baja/", views.recipe_deactivate, name="recipe_deactivate"),
    path("<int:recipe_id>/ingredientes/alta/", views.ingredient_create, name="ingredient_create"),
    path("<int:recipe_id>/ingredientes/<int:ingredient_id>/editar/", views.ingredient_update, name="ingredient_update"),
    path("<int:recipe_id>/ingredientes/<int:ingredient_id>/eliminar/", views.ingredient_delete, name="ingredient_delete"),
]
