import hashlib
import hmac
import os
import re
from flask import Flask, render_template, request

app = Flask(__name__)
app.secret_key = "replace-with-a-long-random-env-secret-in-production"

# Cap raw request payloads at 5 MB so oversized uploads do not exhaust memory;
# our per-file validation below enforces the stricter 2 MB limit with a field error.
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_PLANS = {"free", "pro", "enterprise"}
ALLOWED_INTERESTS = {"frontend", "backend", "security", "devops"}
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
MAX_FILE_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB
EXPECTED_ACCOUNT_TIER = "standard"

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_REGEX = re.compile(r"^\+?[0-9\s\-]{10,15}$")


def sign_hidden_value(value: str) -> str:
    """Create an HMAC-SHA256 signature for a hidden field value."""
    return hmac.new(
        app.secret_key.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def validate_registration(form_data, files):
    """
    WHY VALIDATION RULES ARE DELIBERATELY DUPLICATED HERE:
    Client-side validation (HTML attributes and JavaScript) runs in the user's browser,
    which is an untrusted environment. Anyone can disable JavaScript, remove HTML attributes
    in DevTools, edit hidden fields, or bypass the browser completely with curl or Postman.
    Client-side validation exists solely for fast, accessible user feedback (UX).
    Server-side validation is the real security and data-integrity boundary, so every rule
    must be independently re-enforced on the server without trusting client checks.
    """
    errors = {}

    # 1. Hidden field tamper check (reject immediately if altered)
    account_tier = form_data.get("account_tier", "")
    tier_signature = form_data.get("tier_signature", "")
    expected_signature = sign_hidden_value(EXPECTED_ACCOUNT_TIER)

    if (
        account_tier != EXPECTED_ACCOUNT_TIER
        or not hmac.compare_digest(tier_signature, expected_signature)
    ):
        errors["tamper"] = (
            "Security error: Hidden field tampering detected. Request rejected."
        )
        return errors, {}

    # 2. Full Name (required, minlength=2, maxlength=50)
    full_name = form_data.get("full_name", "").strip()
    if not full_name:
        errors["full_name"] = "Full name is required."
    elif len(full_name) < 2 or len(full_name) > 50:
        errors["full_name"] = "Full name must be between 2 and 50 characters."

    # 3. Email (required, valid format, maxlength=100)
    email = form_data.get("email", "").strip()
    if not email:
        errors["email"] = "Email address is required."
    elif len(email) > 100 or not EMAIL_REGEX.match(email):
        errors["email"] = "Enter a valid email address (max 100 characters)."

    # 4. Password (required, minlength=8, maxlength=64)
    password = form_data.get("password", "")
    if not password:
        errors["password"] = "Password is required."
    elif len(password) < 8 or len(password) > 64:
        errors["password"] = "Password must be between 8 and 64 characters."

    # 5. Phone (required, pattern matching 10-15 digits/spaces/hyphens, optional +)
    phone = form_data.get("phone", "").strip()
    if not phone:
        errors["phone"] = "Phone number is required."
    elif not PHONE_REGEX.match(phone):
        errors["phone"] = (
            "Phone number must be 10 to 15 characters using digits, spaces, hyphens, or a leading +."
        )

    # 6. Age (required, integer, min=18, max=100)
    age_raw = form_data.get("age", "").strip()
    age_val = None
    if not age_raw:
        errors["age"] = "Age is required."
    else:
        try:
            age_val = int(age_raw)
            if age_val < 18 or age_val > 100:
                errors["age"] = "Age must be between 18 and 100."
        except ValueError:
            errors["age"] = "Age must be a whole number."

    # 7. Radio group: Account Plan (required, must be in allowlist)
    plan = form_data.get("plan", "").strip()
    if not plan:
        errors["plan"] = "Please select an account plan."
    elif plan not in ALLOWED_PLANS:
        errors["plan"] = "Invalid account plan selected."

    # 8. Checkbox group: Interests (at least one required, all in allowlist)
    interests = form_data.getlist("interests")
    if not interests:
        errors["interests"] = "Select at least one area of interest."
    elif any(item not in ALLOWED_INTERESTS for item in interests):
        errors["interests"] = "One or more selected interests are invalid."

    # 9. File upload: Resume/ID (required, allowed extension, <= 2 MB)
    uploaded_file = files.get("document")
    filename = ""
    file_size = 0
    if not uploaded_file or not uploaded_file.filename:
        errors["document"] = "Please upload a document (PDF, PNG, or JPG, max 2 MB)."
    else:
        filename = uploaded_file.filename
        _, ext = os.path.splitext(filename.lower())
        uploaded_file.seek(0, os.SEEK_END)
        file_size = uploaded_file.tell()
        uploaded_file.seek(0)

        if ext not in ALLOWED_EXTENSIONS:
            errors["document"] = "Invalid file type. Allowed formats: .pdf, .png, .jpg, .jpeg."
        elif file_size == 0:
            errors["document"] = "Uploaded file cannot be empty."
        elif file_size > MAX_FILE_SIZE_BYTES:
            errors["document"] = "File exceeds the 2 MB size limit."

    cleaned_data = {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "age": age_val,
        "plan": plan,
        "interests": interests,
        "document_name": filename,
        "document_size_kb": round(file_size / 1024, 1),
        "account_tier": account_tier,
    }
    return errors, cleaned_data


@app.errorhandler(413)
def payload_too_large(_error):
    return (
        render_template(
            "form.html",
            errors={"document": "File is way too large. Maximum allowed size is 2 MB."},
            form_data={},
            selected_interests=[],
            account_tier=EXPECTED_ACCOUNT_TIER,
            tier_signature=sign_hidden_value(EXPECTED_ACCOUNT_TIER),
            first_error_field="document",
        ),
        413,
    )


@app.route("/", methods=["GET", "POST"])
def register():
    tier_signature = sign_hidden_value(EXPECTED_ACCOUNT_TIER)

    if request.method == "POST":
        errors, cleaned_data = validate_registration(request.form, request.files)

        if errors:
            first_error_field = next(
                (field for field in errors.keys() if field != "tamper"), None
            )
            return (
                render_template(
                    "form.html",
                    errors=errors,
                    form_data=request.form,
                    selected_interests=request.form.getlist("interests"),
                    account_tier=EXPECTED_ACCOUNT_TIER,
                    tier_signature=tier_signature,
                    first_error_field=first_error_field,
                ),
                400,
            )

        return render_template("success.html", data=cleaned_data), 200

    return render_template(
        "form.html",
        errors={},
        form_data={},
        selected_interests=[],
        account_tier=EXPECTED_ACCOUNT_TIER,
        tier_signature=tier_signature,
        first_error_field=None,
    )


if __name__ == "__main__":
    app.run(debug=True)