"""Canlı Analitik: kiracı izole, salt-okunur performans paneli verisi."""

from collections import Counter, defaultdict

from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    CategoryFeedback,
    EmailApplication,
    WorkspaceCategory,
)
from .taxonomy import categories_for_company, normalize_profile


def _effective(row) -> str:
    manual = row["manual_category"]
    if manual == "unclassified":
        return ""
    return manual or row["predicted_category"] or ""


def _share(count, total):
    return round(count / total, 3) if total else 0


class AnalyticsView(APIView):
    """GET: KPI'lar, uyum oranı, kategori/adapter/kaynak kırılımı, öğrenme."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = request.user.company
        profile = normalize_profile(getattr(company, "workspace_profile", "hr"))

        rows = list(
            EmailApplication.objects.filter(company=company).values(
                "id",
                "manual_category",
                "predicted_category",
                "confidence_score",
                "decision_trace",
                "source",
            )
        )
        total = len(rows)
        effective_rows = [(row, _effective(row)) for row in rows]
        classified = [(row, code) for row, code in effective_rows if code]
        unclassified = total - len(classified)

        confidences = [
            row["confidence_score"] for row in rows if row["confidence_score"] is not None
        ]
        latencies = [
            (row["decision_trace"] or {}).get("latency_ms")
            for row in rows
            if isinstance(row["decision_trace"], dict)
        ]
        latencies = [value for value in latencies if value is not None]

        overridden = [
            row
            for row, _code in classified
            if row["manual_category"] not in ("", "unclassified")
            and row["manual_category"] != row["predicted_category"]
        ]
        agreement_rate = (
            round((len(classified) - len(overridden)) / len(classified), 3)
            if classified
            else 0
        )

        categories = categories_for_company(company)
        counts = Counter(code for _row, code in effective_rows if code)
        distribution = [
            {
                "code": category["code"],
                "label": category["label"],
                "color_key": category["color_key"],
                "count": counts.get(category["code"], 0),
                "share": _share(counts.get(category["code"], 0), total),
            }
            for category in categories
        ]
        known_codes = {category["code"] for category in categories}
        legacy_labels = {
            code: label
            for code, label in EmailApplication.Category.choices
            if code
        }
        legacy_labels.update(
            {
                row.code: row.label
                for row in WorkspaceCategory.objects.filter(company=company)
            }
        )
        # Eski/silinmiş kategori kodları dağılımdan düşmez; paylar toplamı %100 kalır.
        for code, count in counts.most_common():
            if code in known_codes:
                continue
            distribution.append(
                {
                    "code": code,
                    "label": legacy_labels.get(code, code),
                    "color_key": "unclassified",
                    "count": count,
                    "share": _share(count, total),
                }
            )
        distribution.append(
            {
                "code": "unclassified",
                "label": "Sınıflandırılmamış",
                "color_key": "unclassified",
                "count": unclassified,
                "share": _share(unclassified, total),
            }
        )

        adapter_counts = Counter()
        adapter_confidence = defaultdict(list)
        for row in rows:
            trace = row["decision_trace"] if isinstance(row["decision_trace"], dict) else None
            adapter = (trace or {}).get("adapter") or "bilinmiyor"
            adapter_counts[adapter] += 1
            if row["confidence_score"] is not None:
                adapter_confidence[adapter].append(row["confidence_score"])
        decisions = sum(adapter_counts.values()) or 1
        adapter_breakdown = [
            {
                "adapter": adapter,
                "count": count,
                "share": round(count / decisions, 3),
                "avg_confidence": round(
                    sum(adapter_confidence[adapter]) / len(adapter_confidence[adapter]), 3
                )
                if adapter_confidence[adapter]
                else None,
            }
            for adapter, count in adapter_counts.most_common()
        ]

        source_counts = Counter(row["source"] for row in rows)
        source_breakdown = [
            {"source": source, "count": count}
            for source, count in source_counts.most_common()
        ]

        feedback = CategoryFeedback.objects.filter(company=company)
        feedback_by_category = Counter(feedback.values_list("category_code", flat=True))
        labels = {category["code"]: category["label"] for category in categories}
        learning = {
            "learned_examples_count": feedback.count(),
            "feedback_predicted_count": feedback.filter(
                application__isnull=False
            ).values("application").distinct().count(),
            "by_category": [
                {
                    "code": code,
                    "label": labels.get(code, code),
                    "count": count,
                }
                for code, count in feedback_by_category.most_common()
            ],
        }

        return Response(
            {
                "profile": profile,
                "summary": {
                    "total_count": total,
                    "unclassified_count": unclassified,
                    "avg_confidence": round(
                        sum(confidences) / len(confidences), 3
                    ) if confidences else None,
                    "avg_latency_ms": round(
                        sum(latencies) / len(latencies), 1
                    ) if latencies else None,
                },
                "agreement": {
                    "total_classified": len(classified),
                    "overridden_count": len(overridden),
                    "unchanged_count": len(classified) - len(overridden),
                    "agreement_rate": agreement_rate,
                },
                "category_distribution": distribution,
                "adapter_breakdown": adapter_breakdown,
                "source_breakdown": source_breakdown,
                "learning": learning,
                "generated_at": timezone.now(),
            }
        )
