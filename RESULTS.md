# Security Audit & Self-Attack Results

## 1. JavaScript Disabled + Invalid Data
- **Action:** Disabled JavaScript in Chrome DevTools, reloaded the form (all steps became visible via progressive enhancement), and submitted invalid/missing data.
- **Result:** Native HTML5 validation blocked invalid inputs (`required`, `minlength`, `min`/`max`, `pattern`). For checks HTML alone does not enforce (checkbox group requirement, 2 MB file size limit), Flask returned `HTTP 400` with accessible server-side error messages.
- **Evidence:** ![Test 1 Screenshot](screenshots/test1-no-js.png)

## 2. DevTools Tampering (`required` removed, `maxlength` increased)
- **Action:** Removed `required` attributes and changed `maxlength` on `full_name` from `50` to `500` in DevTools, entered 70 characters, left other fields blank, and submitted.
- **Result:** Browser allowed submission, but Flask's duplicated server-side validation caught every violation, returned `HTTP 400`, and displayed inline error text next to each invalid field.
- **Evidence:** ![Test 2 Screenshot](screenshots/test2-devtools-bypass.png)

## 3. Hidden Field Tampering
- **Action:** Changed `<input type="hidden" name="account_tier" value="standard">` to `value="admin"` in DevTools and submitted valid fields.
- **Result:** Flask verified the hidden field and its HMAC-SHA256 signature, detected tampering, and rejected the request with `HTTP 400` and a security rejection banner.
- **Evidence:** ![Test 3 Screenshot](screenshots/test3-hidden-field.png)

## 4. Direct POST via `curl` (Browser Bypassed)
- **Action:** Sent a direct `POST` request with invalid fields using `curl`.
- **Result:** Server returned `HTTP/1.1 400 BAD REQUEST` with validation error messages.
- **Output:**
```text
HTTP/1.1 400 BAD REQUEST
Server: Werkzeug/3.1.9 Python/3.9.6
Date: Wed, 23 Dec 2026 09:06:34 GMT
Content-Type: text/html; charset=utf-8
Content-Length: 9528
Connection: close

<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Multi-Step Registration Form</title>
  <link rel="stylesheet" href="/static/style.css" />
</head>
<body>
  <main class="container">
    <h1>Account Registration</h1>
    <p class="subtitle">All fields marked with * are required.</p>

    
      <div class="alert-banner" role="alert" tabindex="-1" id="tamper-alert">
        <strong>Request Rejected:</strong> Security error: Hidden field tampering detected. Request rejected.
```

## 5. Stored/Reflected XSS Attempt in Name Field
- **Action:** Submitted `<script>alert(1)</script>` in the `full_name` field with all other fields valid.
- **Result:** **Did not execute.** Flask's Jinja2 template engine auto-escaped the HTML tags to `&lt;script&gt;alert(1)&lt;/script&gt;`, rendering the payload as harmless plain text.
- **Evidence:** ![Test 5 Screenshot](screenshots/test5-xss-escaped.png)