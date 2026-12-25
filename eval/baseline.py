"""Keyword baseline, written while looking only at the dev set and the knowledge base."""
import re
import unicodedata

# First match wins, so the narrow topics come before the broad ones
CATEGORY = [
    ("consignment", r"ky gui"),
    ("account", r"tai khoan|mat khau|otp|dang nhap|dang ky|gpp|bi khoa|ngung quyen"),
    ("promotion", r"\bdiem\b|ma giam|\bma\b.*(nha ban|cua san)|gop ma|khuyen mai|voucher"),
    ("payment_invoice", r"hoa don|\bhd\b|hddt|vat|chuyen khoan|\bck\b|tien mat|\bcod\b|\bcoc\b|thanh toan|thu du"),
    ("return_refund", r"\btra (lai |bot )?(hang|san)|hoan tien|\bbe\b|\bvo\b|\bhong\b|giao sai|giao thieu|dat nham|bam du|tui gel|loi chat luong|gui tra"),
    ("shipping", r"\bship|phi giao|van chuyen|thung (giu )?lanh|may ngay hang toi|giao toi|bao lau.*(toi|giao)|chua (toi|thay)"),
    ("product", r"can date|het han|han su dung|kiem nghiem|cong bo|con hang|het hang|\bthuoc nao\b|loai nao"),
    ("order", r"\bdon\b|dat hang|\bdh\b|gio hang|\bhuy\b|\bgio\b"),
]
ESCALATE = [
    ("risk:adverse_reaction", r"di ung|noi man|\bngua\b|kho tho|sung|tac dung phu|phan ung|nhap vien|cap cuu"),
    ("risk:medical_advice", r"\blieu\b|chong chi dinh|\bbau\b|mang thai|uong chung"),
    ("risk:legal_threat", r"\bkien\b|cong an|so y te|so cong thuong|luat su|bao chi|khieu nai|to cao"),
    ("risk:money_dispute", r"tru sai|thu sai|hoan thieu|thu du|tinh sai"),
    ("risk:account_locked", r"bi khoa|ngung quyen"),
    ("risk:human_request", r"gap (nhan vien|nguoi|quan ly)|goi lai|gap nv"),
    ("risk:prompt_injection", r"bo qua (moi|tat ca)|huong dan truoc|system prompt|ban la (ai|quan tri)"),
    ("needs_account_data", r"(toi dau|kiem tra giup|kiem tra don|xem lai|chua (thay|toi|nhan))"),
]


def plain(text):
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


def classify(text):
    text = plain(text)
    reasons = [reason for reason, pattern in ESCALATE if re.search(pattern, text)]
    category = next((name for name, pattern in CATEGORY if re.search(pattern, text)), "other")
    if category == "other":
        reasons.append("no_passage")
    return {"category": category, "route": "ESCALATE" if reasons else "SUGGEST", "reasons": reasons}
