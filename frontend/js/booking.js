// Retrieve the service ID from the page URL.
const parameters = new URLSearchParams(
    window.location.search
);

const serviceId = parameters.get("id");

// An appointment ID indicates rescheduling mode.
const appointmentId =
    parameters.get("appointment_id");

const isRescheduling =
    appointmentId !== null;

const dateInput = document.getElementById(
    "appointment-date"
);

const confirmButton = document.getElementById(
    "confirm-button"
);

let selectedTime = null;


// Convert a date into YYYY-MM-DD using Irish local time.
function formatDate(value) {

    const parts = new Intl.DateTimeFormat("en-GB", {
        timeZone: "Europe/Dublin",
        year: "numeric",
        month: "2-digit",
        day: "2-digit"
    }).formatToParts(value);

    const year = parts.find(p => p.type === "year").value;
    const month = parts.find(p => p.type === "month").value;
    const day = parts.find(p => p.type === "day").value;

    return `${year}-${month}-${day}`;
}


// Retrieve and display the selected service.
async function loadService() {

    const service = await apiRequest(
        "/api/services/" + serviceId
    );

    document.getElementById("service-name")
        .textContent = service.name;

    document.getElementById("provider-name")
        .textContent = "Provider: " + service.provider_name;

    document.getElementById("service-duration")
        .textContent =
            "Duration: " + service.duration_minutes + " minutes";

    document.getElementById("service-price")
        .textContent =
            "Price: €" + Number(service.price).toFixed(2);

    document.getElementById("service-description")
        .textContent = service.description || "";
}


// Retrieve available appointment times from Flask.
async function loadAvailability() {

    const container = document.getElementById("time-slots");

    // Reset the selected time whenever the date changes.
    selectedTime = null;

    confirmButton.disabled = true;

    document.getElementById("selected-time")
        .textContent = "Please select a time.";

    container.replaceChildren();

    if (!dateInput.value) {
        return;
    }

    const requestedDate = dateInput.value;

    try {

        const result = await apiRequest(
            "/api/services/" + serviceId +
            "/availability?date=" + requestedDate
        );

        // Ignore an outdated response if the date has changed.
        if (dateInput.value !== requestedDate) {
            return;
        }

        if (result.available_slots.length === 0) {

            container.textContent =
                "No appointments available for this date.";

            return;
        }

        // Create a button for every available time.
        result.available_slots.forEach(slot => {

            const button = document.createElement("button");

            button.type = "button";

            button.className = "btn btn-outline-primary";

            button.textContent = slot;

            button.onclick = function() {

                // Remove the previous button selection.
                container.querySelectorAll("button")
                    .forEach(item => {

                        item.className =
                            "btn btn-outline-primary";
                    });

                // Highlight the selected appointment time.
                button.className = "btn btn-primary";

                selectedTime = slot;

                confirmButton.disabled = false;

                document.getElementById("selected-time")
                    .textContent = "Selected time: " + slot;
            };

            container.appendChild(button);

        });

    } catch (error) {

        showMessage(error.message);
    }
}


// Refresh availability when a different date is selected.
dateInput.addEventListener(
    "change",
    loadAvailability
);


// Submit the appointment booking.
document.getElementById("booking-form")
    .addEventListener("submit", async function(event) {

        event.preventDefault();

        if (!selectedTime) {

            showMessage("Please select an appointment time.");

            return;
        }

        // Prevent repeated submissions while booking.
        confirmButton.disabled = true;

        dateInput.disabled = true;

        document.querySelectorAll("#time-slots button")
            .forEach(button => button.disabled = true);

        const data = {

            service_id: Number(serviceId),

            appointment_date: dateInput.value,

            start_time: selectedTime
        };

        try {

            let result;

            // Update an existing appointment when rescheduling.
            if (isRescheduling) {

                result = await apiRequest(
                    "/api/appointments/" +
                    appointmentId +
                    "/reschedule",

                    "PATCH",

                    {
                        appointment_date: data.appointment_date,
                        start_time: data.start_time
                    }
                );

                showMessage(result.message, true);

                // Return to the appointment history after success.
                window.location.href = "/appointments.html";

                return;

            } else {

                // Create a new appointment during normal booking.
                result = await apiRequest(
                    "/api/appointments",
                    "POST",
                    data
                );
            }

            showMessage(result.message, true);

            // Reload availability to remove the booked slot.
            await loadAvailability();

        } catch (error) {

            showMessage(error.message);

            // Refresh availability if another user booked the slot.
            await loadAvailability();

        } finally {

            dateInput.disabled = false;
        }
    });


// Initialise the page for an authenticated customer.
async function initialiseBooking() {

    try {

        const user = await requireRole("customer");

        if (!user) {
            return;
        }

        // Configure the page when changing an existing booking.
        if (isRescheduling) {

            // Validate the appointment ID.
            if (!/^[1-9]\d*$/.test(appointmentId)) {

                showMessage("Invalid appointment ID.");

                return;
            }

            // Retrieve only appointments belonging to this customer.
            const appointments = await apiRequest(
                "/api/appointments"
            );

            const appointment = appointments.find(
                item => String(item.id) === appointmentId
            );

            // Ensure the appointment exists and matches the service.
            if (
                !appointment ||
                appointment.status !== "booked" ||
                String(appointment.service_id) !== serviceId
            ) {

                showMessage(
                    "This appointment cannot be rescheduled."
                );

                return;
            }

            // Change the heading and confirmation button.
            document.getElementById("page-title")
                .textContent = "Reschedule Appointment";

            confirmButton.textContent =
                "Confirm Reschedule";
        }


        // Reject missing or invalid service IDs.
        if (!serviceId || !/^[1-9]\d*$/.test(serviceId)) {

            showMessage("Invalid service selected.");

            return;
        }

        const today = new Date();

        const tomorrow = new Date(today);

        tomorrow.setDate(tomorrow.getDate() + 1);

        const maximumDate = new Date(today);

        maximumDate.setDate(maximumDate.getDate() + 90);

        // Configure the permitted booking date range.
        dateInput.min = formatDate(today);

        dateInput.max = formatDate(maximumDate);

        dateInput.value = formatDate(tomorrow);

        await loadService();

        document.getElementById("booking-content")
            .hidden = false;

        await loadAvailability();

    } catch (error) {

        showMessage(error.message);
    }
}

initialiseBooking();