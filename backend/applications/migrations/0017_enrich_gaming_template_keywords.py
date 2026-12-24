from django.db import migrations

NEW_GAMING_KEYWORDS = ("oyun", "ücretsiz", "play store")


def enrich_gaming_categories(apps, schema_editor):
    WorkspaceCategory = apps.get_model("applications", "WorkspaceCategory")
    WorkspaceTemplate = apps.get_model("applications", "WorkspaceTemplate")

    def merged(keywords):
        current = [str(item) for item in (keywords or [])]
        lowered = {item.lower() for item in current}
        for keyword in NEW_GAMING_KEYWORDS:
            if keyword not in lowered:
                current.append(keyword)
        return current

    for category in WorkspaceCategory.objects.filter(label="Kampanya & İndirim"):
        category.keywords = merged(category.keywords)
        category.save(update_fields=["keywords"])

    for template in WorkspaceTemplate.objects.all():
        config = template.config or {}
        changed = False
        for item in config.get("categories") or []:
            if item.get("label") == "Kampanya & İndirim":
                item["keywords"] = merged(item.get("keywords"))
                changed = True
        if changed:
            template.config = config
            template.save(update_fields=["config"])


class Migration(migrations.Migration):

    dependencies = [
        ("applications", "0016_processingevent_company_processingevent_sender_email_and_more"),
    ]

    operations = [
        migrations.RunPython(enrich_gaming_categories, migrations.RunPython.noop),
    ]
