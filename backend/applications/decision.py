"""Karar Röntgeni: her tahmin için kompakt, açıklanabilir bir iz üretir."""

import time

from .classifier import adapter_label, classify, top_matches
from .classifier_custom import top_matches_custom
from .classifier_student import top_matches_student
from .language import detect_language
from .taxonomy import categories_for, categories_for_company


def _labels_by_code(profile, company):
    categories = (
        categories_for_company(company) if company is not None else categories_for(profile)
    )
    return {c["code"]: c["label"] for c in categories}


def build_decision(text: str, profile: str = "hr", company=None, sender: str = ""):
    """(kategori, güven, gerekçe, decision_trace) döner.

    decision_trace: {adapter, latency_ms, language, top_matches, signals}
    """
    started = time.perf_counter()
    category, confidence, reasons = classify(
        text, profile=profile, company=company, sender=sender
    )
    latency_ms = round((time.perf_counter() - started) * 1000, 1)

    if profile == "student":
        matches = top_matches_student(text)
    elif profile == "custom":
        matches = top_matches_custom(company, text, sender=sender)
    else:
        matches = top_matches(text)

    labels = _labels_by_code(profile, company)
    top = [
        {
            "code": match["category"],
            "label": labels.get(match["category"], match["category"]),
            "score": match["score"],
        }
        for match in matches
    ]

    learned_examples = 0
    feedback_used = False
    if profile == "custom" and company is not None:
        from .models import CategoryFeedback

        learned_examples = CategoryFeedback.objects.filter(company=company).count()
        feedback_used = learned_examples > 0 and bool(category)

    trace = {
        "adapter": adapter_label(text, profile),
        "latency_ms": latency_ms,
        "language": detect_language(text),
        "top_matches": top,
        "signals": {
            "rule_hits": reasons,
            "ml_score": confidence if category else 0,
            "feedback_used": feedback_used,
            "learned_examples": learned_examples,
        },
    }
    return category, confidence, reasons, trace
