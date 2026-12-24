from django.db import migrations


def promote_solo_owners(apps, schema_editor):
    """Eski kayıtlarda adminsiz kalan tek kullanıcılı çalışma alanlarını düzeltir.

    Kendi hesabını açan kullanıcı alanın yöneticisi olmalıdır; eski kayıtlar
    ``user`` rolü + varsayılan HR profiliyle kalmıştı. Demo hesaplarına dokunulmaz.
    """
    Company = apps.get_model("companies", "Company")
    User = apps.get_model("accounts", "User")
    Role = apps.get_model("accounts", "Role")

    candidates = []
    for company in Company.objects.all():
        users = list(User.objects.filter(company_id=company.id).select_related("role"))
        if len(users) != 1:
            continue
        user = users[0]
        if (user.email or "").endswith("@demo.test"):
            continue
        if any(item.role.code == "admin" for item in users):
            continue
        if user.role.code != "user":
            continue
        candidates.append((company, user))
    if not candidates:
        return

    admin_role, _ = Role.objects.get_or_create(
        code="admin", defaults={"name": "Admin"}
    )
    for company, user in candidates:
        user.role = admin_role
        user.save(update_fields=["role"])
        if company.workspace_profile == "hr":
            company.workspace_profile = "custom"
            company.save(update_fields=["workspace_profile"])


class Migration(migrations.Migration):

    dependencies = [
        ("companies", "0006_company_workspace_template"),
        ("accounts", "0002_user_password_changed_at"),
    ]

    operations = [
        migrations.RunPython(promote_solo_owners, migrations.RunPython.noop),
    ]
