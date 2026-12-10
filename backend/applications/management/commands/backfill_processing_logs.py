"""Mevcut kayıtlar için işlem günlüğünü geriye dönük doldurur.

Kullanım:
    python manage.py backfill_processing_logs
"""

from django.core.management.base import BaseCommand

from applications.models import EmailApplication, ProcessingEvent


class Command(BaseCommand):
    help = "ProcessingEvent kaydı olmayan başvurulara adım günlüğü üretir."

    def handle(self, *args, **options):
        created = 0
        apps = EmailApplication.objects.filter(processing_events__isnull=True)
        for app in apps.iterator():
            extracted = app.extracted_data or {}
            documents = []
            if app.source == EmailApplication.Source.IMAP or app.uid is not None:
                documents.append(
                    ProcessingEvent(
                        application=app,
                        step=ProcessingEvent.Step.FETCHED,
                        detail={
                            "mailbox": app.mailbox,
                            "uid": app.uid,
                            "uid_validity": app.uid_validity,
                        },
                    )
                )
            documents.append(
                ProcessingEvent(
                    application=app,
                    step=ProcessingEvent.Step.PARSED,
                    detail={
                        "subject": app.subject,
                        "sender_email": app.sender_email,
                        "body_chars": len(app.body_text or ""),
                        "html_chars": len(app.body_html or ""),
                        "message_id": app.message_id,
                    },
                )
            )
            documents.append(
                ProcessingEvent(
                    application=app,
                    step=ProcessingEvent.Step.ATTACHMENT_EXTRACTED,
                    detail={
                        "count": app.attachment_count,
                        "text_chars": len(app.attachment_text or ""),
                        "note": "backfill",
                    },
                )
            )
            documents.append(
                ProcessingEvent(
                    application=app,
                    step=ProcessingEvent.Step.CLEANED,
                    detail={"chars": len(app.clean_text or "")},
                )
            )
            documents.append(
                ProcessingEvent(
                    application=app,
                    step=ProcessingEvent.Step.CLASSIFIED,
                    detail={
                        "adapter": "Adapter-1 (kural tabanlı)",
                        "category": app.predicted_category or "Sınıflandırılmamış",
                        "confidence": app.confidence_score or 0,
                        "reasons": app.prediction_reason or [],
                        "note": "backfill",
                    },
                )
            )
            documents.append(
                ProcessingEvent(
                    application=app,
                    step=ProcessingEvent.Step.EXTRACTED,
                    detail={
                        "phone_found": bool(extracted.get("phone")),
                        "skills_count": len(extracted.get("skills") or []),
                        "experience_years": extracted.get("experience_years"),
                    },
                )
            )
            documents.append(
                ProcessingEvent(
                    application=app,
                    step=ProcessingEvent.Step.SAVED,
                    detail={
                        "source": "imap" if app.uid is not None else app.source,
                        "note": "backfill",
                    },
                )
            )
            ProcessingEvent.objects.bulk_create(documents)
            # Zaman çizelgesi tutarlılığı: adımlar kaydın kendi oluşma zamanını taşır
            ProcessingEvent.objects.filter(application=app).update(
                created_at=app.created_at
            )
            created += 1
        self.stdout.write(f"Backfill tamam: {created} başvuruya günlük üretildi.")
