from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("catalog", "0003_replenishment")]

    operations = [
        migrations.AlterModelOptions(
            name="commercialpresentation",
            options={"base_manager_name": "objects", "ordering": ("material__name", "name", "code"),
                     "verbose_name": "presentación comercial", "verbose_name_plural": "presentaciones comerciales"},
        ),
        migrations.AlterModelOptions(
            name="rawmaterial",
            options={"base_manager_name": "objects", "ordering": ("name", "code"),
                     "verbose_name": "materia prima", "verbose_name_plural": "materias primas"},
        ),
        migrations.AlterModelOptions(
            name="supplier", options={"base_manager_name": "objects", "ordering": ("name", "code")},
        ),
    ]
