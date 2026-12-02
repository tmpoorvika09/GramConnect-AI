document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("complaintForm");

    if (!form) return;

    let currentStep = 1;

    const panels = document.querySelectorAll(".wizard-panel");

    const steps = document.querySelectorAll(".progress-step");

    const previousBtn = document.getElementById("previousBtn");

    const nextBtn = document.getElementById("nextBtn");

    const submitBtn = document.getElementById("submitBtn");

    const stepCounter = document.getElementById("stepCounter");

    const progressFill = document.getElementById("progressFill");

    const categoryInput = document.getElementById("category");

    const photoInput = document.getElementById("photos");

    const previewArea = document.getElementById("photoPreview");

    const uploadArea = document.getElementById("uploadArea");

    let selectedPhotos = [];


    // DISPLAY ONE STEP AT A TIME

    function showStep(step) {

        currentStep = step;

        panels.forEach(panel => {

            panel.classList.toggle(
                "active",
                Number(panel.dataset.panel) === step
            );

        });


        steps.forEach(item => {

            const number = Number(item.dataset.step);

            item.classList.toggle("active", number === step);

            item.classList.toggle("completed", number < step);

        });


        progressFill.style.width =
            ((step - 1) / 3 * 100) + "%";


        previousBtn.disabled = step === 1;

        nextBtn.classList.toggle("hidden", step === 4);

        submitBtn.classList.toggle("hidden", step !== 4);

        stepCounter.textContent = `Step ${step} of 4`;


        if (step === 4) {

            updateReview();

        }

        window.scrollTo({
            top: document.querySelector(".wizard-card").offsetTop - 20,
            behavior: "smooth"
        });

    }


    // VALIDATE CURRENT STEP

    function validateStep() {

        if (currentStep === 1) {

            const title = document.getElementById("title");

            if (!title.value.trim()) {

                title.focus();

                title.reportValidity();

                return false;

            }

            if (!categoryInput.value) {

                alert("Please select a complaint category.");

                return false;

            }

        }


        if (currentStep === 2) {

            const requiredFields = [
                "village",
                "gram_panchayat",
                "description"
            ];

            for (const id of requiredFields) {

                const field = document.getElementById(id);

                if (!field.value.trim() || !field.checkValidity()) {

                    field.focus();

                    field.reportValidity();

                    return false;

                }

            }

        }

        return true;

    }


    // NEXT BUTTON

    nextBtn.addEventListener("click", function () {

        if (validateStep()) {

            showStep(currentStep + 1);

        }

    });


    // PREVIOUS BUTTON

    previousBtn.addEventListener("click", function () {

        showStep(currentStep - 1);

    });


    // CATEGORY SELECTION

    document.querySelectorAll(".category-card").forEach(card => {

        card.addEventListener("click", function () {

            document.querySelectorAll(".category-card")
                .forEach(item => item.classList.remove("selected"));

            this.classList.add("selected");

            categoryInput.value = this.dataset.category;

        });

    });


    // DESCRIPTION CHARACTER COUNTER

    const description = document.getElementById("description");

    description.addEventListener("input", function () {

        document.getElementById("charCount").textContent =
            `${description.value.length} / 2000`;

    });


    // PHOTO UPLOAD AND PREVIEW

    function updatePhotos() {

        const dataTransfer = new DataTransfer();

        selectedPhotos.forEach(photo => {

            dataTransfer.items.add(photo);

        });

        photoInput.files = dataTransfer.files;

        previewArea.innerHTML = "";


        selectedPhotos.forEach((photo, index) => {

            const reader = new FileReader();

            reader.onload = function (event) {

                const card = document.createElement("div");

                card.className = "photo-item";

                const image = document.createElement("img");

                image.src = event.target.result;

                image.alt = "Selected complaint photograph";

                const removeButton = document.createElement("button");

                removeButton.type = "button";

                removeButton.textContent = "×";

                removeButton.setAttribute("aria-label", "Remove photo");

                removeButton.addEventListener("click", function () {

                    selectedPhotos.splice(index, 1);

                    updatePhotos();

                });

                card.appendChild(image);

                card.appendChild(removeButton);

                previewArea.appendChild(card);

            };

            reader.readAsDataURL(photo);

        });

    }


    function addPhotos(files) {

        const incoming = Array.from(files);

        if (selectedPhotos.length + incoming.length > 5) {

            alert("You can upload a maximum of five photos.");

            return;

        }

        for (const file of incoming) {

            if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {

                alert("Only JPG, PNG and WEBP images are allowed.");

                return;

            }

            if (file.size > 5 * 1024 * 1024) {

                alert("Each photo must be smaller than 5 MB.");

                return;

            }

        }

        selectedPhotos = selectedPhotos.concat(incoming);

        updatePhotos();

    }


    photoInput.addEventListener("change", function () {

        addPhotos(this.files);

    });


    // DRAG AND DROP

    ["dragenter", "dragover"].forEach(eventName => {

        uploadArea.addEventListener(eventName, function (event) {

            event.preventDefault();

            uploadArea.classList.add("dragging");

        });

    });


    ["dragleave", "drop"].forEach(eventName => {

        uploadArea.addEventListener(eventName, function (event) {

            event.preventDefault();

            uploadArea.classList.remove("dragging");

        });

    });


    uploadArea.addEventListener("drop", function (event) {

        addPhotos(event.dataTransfer.files);

    });


    // REVIEW DETAILS

    function updateReview() {

        function value(id) {

            return document.getElementById(id).value.trim() || "Not provided";

        }

        document.getElementById("reviewTitle").textContent =
            value("title");

        document.getElementById("reviewCategory").textContent =
            categoryInput.value;

        document.getElementById("reviewVillage").textContent =
            value("village");

        document.getElementById("reviewPanchayat").textContent =
            value("gram_panchayat");

        document.getElementById("reviewWard").textContent =
            value("ward");

        document.getElementById("reviewLandmark").textContent =
            value("landmark");

        document.getElementById("reviewDescription").textContent =
            value("description");

        document.getElementById("reviewPhotos").textContent =
            selectedPhotos.length
                ? `${selectedPhotos.length} photographs attached`
                : "No photographs attached";

    }


    // EDIT BUTTONS

    document.querySelectorAll("[data-edit]").forEach(button => {

        button.addEventListener("click", function () {

            showStep(Number(this.dataset.edit));

        });

    });


    // FINAL SUBMISSION CHECK

    form.addEventListener("submit", function (event) {

        const confirmation = document.getElementById("confirmCheck");

        if (!confirmation.checked) {

            event.preventDefault();

            alert("Please confirm your complaint details before submitting.");

        }

    });


    // START AT STEP ONE

    showStep(1);

});