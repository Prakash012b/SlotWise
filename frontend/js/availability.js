// Retrieve the availability form and time inputs.
const availabilityForm = document.getElementById(
    "availability-form"
);

const openingInput = document.getElementById(
    "opening-time"
);

const closingInput = document.getElementById(
    "closing-time"
);


// Retrieve the provider's saved working hours.
async function loadWorkingHours() {

    const availability = await apiRequest(
        "/api/provider/availability"
    );

    openingInput.value = availability.opening_time;

    closingInput.value = availability.closing_time;
}


// Update working hours when the form is submitted.
availabilityForm.addEventListener(
    "submit",
    async function(event) {

        // Prevent normal HTML form submission.
        event.preventDefault();

        const openingTime = openingInput.value;

        const closingTime = closingInput.value;

        // Perform basic frontend validation.
        if (
            !openingTime ||
            !closingTime ||
            openingTime >= closingTime
        ) {

            showMessage(
                "Closing time must be after opening time."
            );

            return;
        }

        const button = availabilityForm.querySelector(
            'button[type="submit"]'
        );

        button.disabled = true;

        try {

            // Send updated working hours to the REST API.
            const result = await apiRequest(

                "/api/provider/availability",

                "PUT",

                {
                    opening_time: openingTime,
                    closing_time: closingTime
                }
            );

            showMessage(result.message, true);

            // Reload the saved database values.
            await loadWorkingHours();

        } catch (error) {

            showMessage(error.message);

        } finally {

            button.disabled = false;
        }
    }
);


// Initialise the provider availability page.
async function initialiseAvailability() {

    try {

        // Only providers can access these settings.
        const user = await requireRole("provider");

        if (!user) {
            return;
        }

        // Load existing working hours.
        await loadWorkingHours();

        document.getElementById(
            "availability-content"
        ).hidden = false;

    } catch (error) {

        showMessage(error.message);
    }
}


// Load availability settings when the page opens.
initialiseAvailability();