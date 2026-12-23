document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("registration-form");
  if (!form) return;

  // Enable progressive multi-step UI and custom accessible validation only when JS is running.
  // When JS is disabled, native HTML validation and all steps remain active automatically.
  form.classList.add("js-enabled");
  form.setAttribute("novalidate", "novalidate");

  const steps = Array.from(form.querySelectorAll(".form-step"));
  const indicators = Array.from(document.querySelectorAll("[data-step-indicator]"));
  const indicatorBar = document.querySelector(".step-indicator");
  const stepActionBars = form.querySelectorAll(".step-actions");
  const prevButtons = form.querySelectorAll(".btn-prev");
  const nextButtons = form.querySelectorAll(".btn-next");

  if (indicatorBar) indicatorBar.hidden = false;
  stepActionBars.forEach((bar) => (bar.hidden = false));
  prevButtons.forEach((btn) => (btn.hidden = false));

  let currentStepIndex = 0;

  function showStep(index) {
    currentStepIndex = index;
    steps.forEach((step, idx) => {
      step.classList.toggle("is-active", idx === index);
    });
    indicators.forEach((item, idx) => {
      if (idx === index) {
        item.setAttribute("aria-current", "step");
      } else {
        item.removeAttribute("aria-current");
      }
    });
  }

  function setError(element, errorId, message) {
    const errorEl = document.getElementById(errorId);
    if (message) {
      element.setAttribute("aria-invalid", "true");
      if (errorEl) errorEl.textContent = `Error: ${message}`;
    } else {
      element.setAttribute("aria-invalid", "false");
      if (errorEl) errorEl.textContent = "";
    }
  }

  function validateField(input) {
    const id = input.id;
    const val = input.value.trim();

    if (id === "full_name") {
      if (!val) return "Full name is required.";
      if (val.length < 2 || val.length > 50) return "Full name must be between 2 and 50 characters.";
      return "";
    }

    if (id === "email") {
      if (!val) return "Email address is required.";
      if (input.validity.typeMismatch || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(val)) {
        return "Enter a valid email address.";
      }
      if (val.length > 100) return "Email must be 100 characters or fewer.";
      return "";
    }

    if (id === "password") {
      if (!input.value) return "Password is required.";
      if (input.value.length < 8 || input.value.length > 64) {
        return "Password must be between 8 and 64 characters.";
      }
      return "";
    }

    if (id === "phone") {
      if (!val) return "Phone number is required.";
      if (!/^\+?[0-9\s\-]{10,15}$/.test(val)) {
        return input.title || "Enter a valid phone number (10–15 characters).";
      }
      return "";
    }

    if (id === "age") {
      if (!val) return "Age is required.";
      const num = Number(val);
      if (!Number.isInteger(num) || num < 18 || num > 100) {
        return "Age must be a whole number between 18 and 100.";
      }
      return "";
    }

    if (id === "document") {
      const file = input.files[0];
      if (!file) return "Please upload a document (PDF, PNG, or JPG, max 2 MB).";
      const allowed = [".pdf", ".png", ".jpg", ".jpeg"];
      const lowerName = file.name.toLowerCase();
      if (!allowed.some((ext) => lowerName.endsWith(ext))) {
        return "Invalid file type. Allowed formats: .pdf, .png, .jpg, .jpeg.";
      }
      if (file.size === 0) return "Uploaded file cannot be empty.";
      if (file.size > 2 * 1024 * 1024) return "File exceeds the 2 MB size limit.";
      return "";
    }

    return "";
  }

  function validateStep(stepIndex) {
    const stepEl = steps[stepIndex];
    let firstInvalid = null;

    // Validate standard inputs in this step
    const inputs = stepEl.querySelectorAll(
      'input[type="text"], input[type="email"], input[type="password"], input[type="tel"], input[type="number"], input[type="file"]'
    );
    inputs.forEach((input) => {
      const message = validateField(input);
      setError(input, `${input.id}-error`, message);
      if (message && !firstInvalid) firstInvalid = input;
    });

    // Validate radio group (Step 2)
    const planGroup = stepEl.querySelector("#plan-group");
    if (planGroup) {
      const checkedPlan = planGroup.querySelector('input[name="plan"]:checked');
      const msg = checkedPlan ? "" : "Please select an account plan.";
      setError(planGroup, "plan-error", msg);
      if (msg && !firstInvalid) firstInvalid = planGroup.querySelector('input[name="plan"]');
    }

    // Validate checkbox group (Step 3)
    const interestsGroup = stepEl.querySelector("#interests-group");
    if (interestsGroup) {
      const checkedInterests = interestsGroup.querySelectorAll('input[name="interests"]:checked');
      const msg = checkedInterests.length > 0 ? "" : "Select at least one area of interest.";
      setError(interestsGroup, "interests-error", msg);
      if (msg && !firstInvalid) {
        firstInvalid = interestsGroup.querySelector('input[name="interests"]');
      }
    }

    return firstInvalid;
  }

  nextButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const firstInvalid = validateStep(currentStepIndex);
      if (firstInvalid) {
        firstInvalid.focus();
        return;
      }
      if (currentStepIndex < steps.length - 1) {
        showStep(currentStepIndex + 1);
      }
    });
  });

  prevButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      if (currentStepIndex > 0) {
        showStep(currentStepIndex - 1);
      }
    });
  });

  form.addEventListener("submit", (event) => {
    for (let i = 0; i < steps.length; i++) {
      const firstInvalid = validateStep(i);
      if (firstInvalid) {
        event.preventDefault();
        showStep(i);
        firstInvalid.focus();
        return;
      }
    }
  });

  // If the server returned validation errors, jump straight to the step with the first error
  const serverFirstError = form.dataset.firstError;
  if (serverFirstError) {
    const targetEl =
      document.getElementById(serverFirstError) ||
      document.querySelector(`[name="${serverFirstError}"]`);
    if (targetEl) {
      const parentStep = targetEl.closest(".form-step");
      const targetIndex = steps.indexOf(parentStep);
      showStep(targetIndex >= 0 ? targetIndex : 0);
      targetEl.focus();
      return;
    }
  }

  showStep(0);
});