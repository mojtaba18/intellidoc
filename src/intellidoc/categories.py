"""Initial, deliberately narrow contract-review category inventory."""

from __future__ import annotations

CATEGORY_TYPES = {
    "governing_law": "text",
    "termination_for_convenience": "binary",
    "anti_assignment": "binary",
    "cap_on_liability": "binary",
    "audit_rights": "binary",
    "insurance": "binary",
    "renewal_term": "text",
    "notice_period_to_terminate_renewal": "text",
}

CATEGORY_LABELS = {
    "governing_law": "Governing Law",
    "termination_for_convenience": "Termination For Convenience",
    "anti_assignment": "Anti-Assignment",
    "cap_on_liability": "Cap On Liability",
    "audit_rights": "Audit Rights",
    "insurance": "Insurance",
    "renewal_term": "Renewal Term",
    "notice_period_to_terminate_renewal": "Notice Period To Terminate Renewal",
}
