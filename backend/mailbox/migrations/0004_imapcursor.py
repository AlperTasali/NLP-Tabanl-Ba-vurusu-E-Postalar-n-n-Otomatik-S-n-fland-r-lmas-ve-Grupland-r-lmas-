from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("companies", "0001_initial"),
        ("mailbox", "0003_imapcompanyconfig"),
    ]

    operations = [
        migrations.CreateModel(
            name="ImapCursor",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "mailbox",
                    models.CharField(
                        default="INBOX", max_length=255, verbose_name="posta kutusu"
                    ),
                ),
                ("uid_validity", models.BigIntegerField(verbose_name="UIDVALIDITY")),
                ("last_uid", models.BigIntegerField(default=0, verbose_name="son işlenen UID")),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "company",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="imap_cursors",
                        to="companies.company",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("company", "mailbox", "uid_validity"),
                        name="uniq_imap_cursor_company_mailbox_validity",
                    )
                ]
            },
        ),
    ]
