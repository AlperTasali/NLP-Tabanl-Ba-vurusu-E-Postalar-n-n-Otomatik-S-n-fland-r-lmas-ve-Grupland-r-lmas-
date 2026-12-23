from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("companies", "0004_alter_company_workspace_profile"),
    ]

    operations = [
        migrations.AddField(
            model_name="company",
            name="workspace_category_seq",
            field=models.PositiveSmallIntegerField(
                default=0, verbose_name="kategori kod sayacı"
            ),
        ),
    ]
