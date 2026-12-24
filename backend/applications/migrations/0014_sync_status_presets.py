from django.db import migrations

from applications.status_presets import STATUS_PRESETS

TEMPLATE_LABEL_SETS = {
    "freelancer": {"Müşteri", "Teklif", "Fatura", "Destek", "Gürültü"},
    "ecommerce": {"Sipariş", "İade", "Ödeme", "Pazarlama"},
    "club": {"Etkinlik", "Üye", "Sponsor", "Resmi"},
    "github": {"Pull Request", "Issue", "CI/CD", "Güvenlik"},
    "gaming": {
        "Kampanya & İndirim",
        "Fatura & Makbuz",
        "Hesap & Güvenlik",
        "Destek & İade",
        "Topluluk & Etkinlik",
    },
    "campus": {
        "Sınav & Not",
        "Ödev & Proje",
        "Staj & Kariyer",
        "Kulüp & Etkinlik",
        "İdari Duyuru",
    },
}

LEGACY_HR = list(STATUS_PRESETS["hr"])


def sync_status_presets(apps, schema_editor):
    Company = apps.get_model("companies", "Company")
    Category = apps.get_model("applications", "WorkspaceCategory")
    Status = apps.get_model("applications", "ApplicationStatus")
    Application = apps.get_model("applications", "EmailApplication")
    History = apps.get_model("applications", "PredictionHistory")

    for company in Company.objects.all():
        profile = company.workspace_profile
        categories = set(
            Category.objects.filter(company=company).values_list("label", flat=True)
        )
        template = next(
            (key for key, labels in TEMPLATE_LABEL_SETS.items() if categories == labels),
            "",
        )
        if profile == "custom" and template and not company.workspace_template:
            company.workspace_template = template
            company.save(update_fields=["workspace_template"])

        if profile == "student":
            preset_key = "student"
        elif profile == "custom":
            preset_key = company.workspace_template if company.workspace_template in STATUS_PRESETS else "custom"
        else:
            continue

        existing = list(
            Status.objects.filter(company=company).order_by("position", "id")
        )
        signature = [(row.key, row.label, row.tone) for row in existing]
        if existing and signature != LEGACY_HR:
            continue

        preset = list(STATUS_PRESETS[preset_key])
        Status.objects.filter(company=company).delete()
        Status.objects.bulk_create(
            [
                Status(
                    company=company,
                    key=key,
                    label=label,
                    tone=tone,
                    position=index,
                )
                for index, (key, label, tone) in enumerate(preset, start=1)
            ]
        )
        valid = [key for key, _label, _tone in preset]
        replacement = "new" if "new" in valid else valid[0]
        affected = list(
            Application.objects.filter(company=company)
            .exclude(status__in=valid)
            .only("id", "status")
        )
        if affected:
            Application.objects.filter(id__in=[app.id for app in affected]).update(
                status=replacement
            )
            History.objects.bulk_create(
                [
                    History(
                        application_id=app.id,
                        kind="status",
                        old_status=app.status,
                        new_status=replacement,
                    )
                    for app in affected
                ]
            )


class Migration(migrations.Migration):

    dependencies = [
        ("applications", "0013_alter_emailapplication_status_and_more"),
        ("companies", "0006_company_workspace_template"),
    ]

    operations = [
        migrations.RunPython(sync_status_presets, migrations.RunPython.noop),
    ]
