
document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("complaintForm");

    if (!form) return;

    let currentStep = 1;
    const totalSteps = 4;

    const panels = document.querySelectorAll(".wizard-panel");
    const progressSteps = document.querySelectorAll(".progress-step");
    const categoryCards = document.querySelectorAll(".category-card");

    const categoryInput = document.getElementById("category");
    const nextBtn = document.getElementById("nextBtn");
    const previousBtn = document.getElementById("previousBtn");
    const submitBtn = document.getElementById("submitBtn");
    const stepCounter = document.getElementById("stepCounter");
    const progressFill = document.getElementById("progressFill");

    // 1. CATEGORY SELECTION
    categoryCards.forEach(function (card) {
        card.addEventListener("click", function () {
            categoryCards.forEach(function (item) {
                item.classList.remove("selected");
            });

            card.classList.add("selected");
            categoryInput.value = card.dataset.category;
        });
    });

    // 2. VALIDATE EACH STEP
    function validateStep(step) {
        if (step === 1) {
            const title = document.getElementById("title").value.trim();

            if (!title) {
                alert("Please enter a complaint title.");
                return false;
            }

            if (!categoryInput.value) {
                alert("Please select a complaint category.");
                return false;
            }
        }

        if (step === 2) {
            const requiredFields = [
                "village",
                "gram_panchayat",
                "description"
            ];

            for (const fieldId of requiredFields) {
                const field = document.getElementById(fieldId);

                if (!field.value.trim()) {
                    alert("Please fill in all required location and description fields.");
                    field.focus();
                    return false;
                }

                if (!field.checkValidity()) {
                    alert("Please enter valid information in the required fields.");
                    field.focus();
                    return false;
                }
            }
        }

        return true;
    }

    // 3. DISPLAY STEP
    function showStep(step) {
        currentStep = step;

        panels.forEach(function (panel) {
            panel.classList.toggle(
                "active",
                Number(panel.dataset.panel) === step
            );
        });

        progressSteps.forEach(function (item) {
            const stepNumber = Number(item.dataset.step);

            item.classList.toggle("active", stepNumber === step);
            item.classList.toggle("completed", stepNumber < step);
        });

        if (progressFill) {
            progressFill.style.width = ((step - 1) / (totalSteps - 1) * 100) + "%";
        }

        previousBtn.disabled = step === 1;
        nextBtn.classList.toggle("hidden", step === totalSteps);
        submitBtn.classList.toggle("hidden", step !== totalSteps);

        stepCounter.textContent = `Step ${step} of ${totalSteps}`;

        if (step === 4) {
            updateReview();
        }

        window.scrollTo({
            top: 0,
            behavior: "smooth"
        });
    }

    // 4. CONTINUE BUTTON
    nextBtn.addEventListener("click", function () {
        if (!validateStep(currentStep)) return;

        if (currentStep < totalSteps) {
            showStep(currentStep + 1);
        }
    });

    // 5. PREVIOUS BUTTON
    previousBtn.addEventListener("click", function () {
        if (currentStep > 1) {
            showStep(currentStep - 1);
        }
    });

    // 6. EDIT BUTTONS IN REVIEW
    document.querySelectorAll("[data-edit]").forEach(function (button) {
        button.addEventListener("click", function () {
            showStep(Number(button.dataset.edit));
        });
    });

    // 7. UPDATE REVIEW DETAILS
    function updateReview() {
        function setText(id, value) {
            const element = document.getElementById(id);
            if (element) element.textContent = value || "-";
        }

        setText("reviewTitle", document.getElementById("title").value);
        setText("reviewCategory", categoryInput.value);
        setText("reviewVillage", document.getElementById("village").value);
        setText("reviewPanchayat", document.getElementById("gram_panchayat").value);
        setText("reviewWard", document.getElementById("ward").value);
        setText("reviewLandmark", document.getElementById("landmark").value);
        setText("reviewDescription", document.getElementById("description").value);

        const photos = document.getElementById("photos").files;
        setText(
            "reviewPhotos",
            photos.length
                ? photos.length + " photograph(s) selected."
                : "No photos attached."
        );
    }

    // 8. DESCRIPTION CHARACTER COUNT
    const description = document.getElementById("description");
    const charCount = document.getElementById("charCount");

    description.addEventListener("input", function () {
        charCount.textContent = description.value.length + " / 2000";
    });

    // 9. PHOTO PREVIEW
    const photoInput = document.getElementById("photos");
    const photoPreview = document.getElementById("photoPreview");

    photoInput.addEventListener("change", function () {
        photoPreview.innerHTML = "";

        if (photoInput.files.length > 5) {
            alert("You can upload a maximum of 5 photos.");
            photoInput.value = "";
            return;
        }

        for (const file of photoInput.files) {
            if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
                alert("Please select JPG, PNG or WEBP images only.");
                photoInput.value = "";
                photoPreview.innerHTML = "";
                return;
            }

            if (file.size > 5 * 1024 * 1024) {
                alert("Each photo must be smaller than 5 MB.");
                photoInput.value = "";
                photoPreview.innerHTML = "";
                return;
            }

            const image = document.createElement("img");
            image.src = URL.createObjectURL(file);
            image.alt = "Selected complaint photo";
            image.style.width = "100px";
            image.style.height = "100px";
            image.style.objectFit = "cover";
            image.style.margin = "8px";
            image.style.borderRadius = "10px";

            photoPreview.appendChild(image);
        }
    });

    // 10. FINAL SUBMISSION VALIDATION
    form.addEventListener("submit", function (event) {
        if (!validateStep(1) || !validateStep(2)) {
            event.preventDefault();
            return;
        }

        const confirmation = document.getElementById("confirmCheck");

        if (!confirmation.checked) {
            event.preventDefault();
            alert("Please confirm that your complaint information is correct.");
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = "Submitting...";
    });

    // INITIAL STEP
    showStep(1);
});
