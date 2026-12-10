from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("access", "0001_initial"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="organization",
            options={
                "ordering": ("code",),
                "verbose_name": "organización",
                "verbose_name_plural": "organizaciones",
                "permissions": [("create_organization", "Can create organizations")],
            },
        ),
    ]
