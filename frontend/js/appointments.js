// Store the authenticated user's information.
let currentUser = null;


// Create a paragraph safely using textContent.
function createParagraph(label, value) {

    const paragraph = document.createElement("p");

    paragraph.textContent = label + value;

    paragraph.className = "mb-2";

    return paragraph;
}


// Check whether an appointment has already started.
function isPastAppointment(appointment) {

    // Retrieve the current date and time in Ireland.
    const parts = new Intl.DateTimeFormat("en-GB", {

        timeZone: "Europe/Dublin",
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        hourCycle: "h23"

    }).formatToParts(new Date());

    // Convert date components into a comparable string.
    const values = Object.fromEntries(

        parts.map(part => [part.type, part.value])

    );

    const now =

        `${values.year}-${values.month}-${values.day}` +
        `T${values.hour}:${values.minute}`;

    const appointmentStart =

        appointment.appointment_date +
        "T" +
        appointment.start_time;

    return appointmentStart <= now;
}


// Retrieve appointments from the Flask REST API.
async function loadAppointments() {

    const container = document.getElementById(
        "appointment-list"
    );

    try {

        const appointments = await apiRequest(
            "/api/appointments"
        );

        // Remove previous appointment cards.
        container.replaceChildren();

        if (appointments.length === 0) {

            container.textContent =
                "No appointments found.";

            return;
        }

        // Create one card for every appointment.
        appointments.forEach(appointment => {

            const column = document.createElement("div");

            column.className = "col-md-6 mb-3";

            const card = document.createElement("div");

            card.className = "card p-3 h-100";

            // Display the service name.
            const title = document.createElement("h4");

            title.textContent = appointment.service_name;

            card.appendChild(title);

            // Display the appropriate name for each role.
            if (currentUser.role === "customer") {

                card.appendChild(
                    createParagraph(
                        "Provider: ",
                        appointment.provider_name
                    )
                );

            } else {

                card.appendChild(
                    createParagraph(
                        "Customer: ",
                        appointment.customer_name
                    )
                );
            }

            // Display appointment date and time.
            card.appendChild(
                createParagraph(
                    "Date: ",
                    appointment.appointment_date
                )
            );

            card.appendChild(
                createParagraph(
                    "Time: ",
                    appointment.start_time +
                    " - " +
                    appointment.end_time
                )
            );

            card.appendChild(
                createParagraph(
                    "Current service price: €",
                    Number(appointment.price).toFixed(2)
                )
            );

            // Display appointment status.
            const status = document.createElement("p");

            status.textContent =
                "Status: " + appointment.status;

            status.className =
                appointment.status === "booked"
                    ? "text-success fw-bold"
                    : "text-secondary fw-bold";

            card.appendChild(status);

            // Only active future appointments can be cancelled.
            if (
                appointment.status === "booked" &&
                !isPastAppointment(appointment)
            ) {

                // Only customers can reschedule their own appointments.
                if (currentUser.role === "customer") {

                    const rescheduleButton =
                        document.createElement("a");

                    rescheduleButton.className =
                        "btn btn-primary mt-2";

                    rescheduleButton.textContent =
                        "Reschedule Appointment";

                    // Reuse the booking page and pass the appointment ID.
                    rescheduleButton.href =
                        "/book_appointment.html?id=" +
                        appointment.service_id +
                        "&appointment_id=" +
                        appointment.id;

                    card.appendChild(rescheduleButton);
                }

                const cancelButton =
                    document.createElement("button");

                cancelButton.type = "button";

                cancelButton.className =
                    "btn btn-outline-danger mt-2";

                cancelButton.textContent =
                    "Cancel Appointment";

                cancelButton.onclick = function() {

                    cancelAppointment(
                        appointment.id,
                        cancelButton
                    );
                };

                card.appendChild(cancelButton);
            }

            // Add the completed card to the page.
            column.appendChild(card);

            container.appendChild(column);
        });

    } catch (error) {

        showMessage(error.message);
    }
}


// Cancel an appointment using the REST API.
async function cancelAppointment(id, button) {

    // Ask the user to confirm the cancellation.
    const confirmed = window.confirm(
        "Are you sure you want to cancel this appointment?"
    );

    if (!confirmed) {
        return;
    }

    // Prevent repeated cancellation requests.
    button.disabled = true;

    try {

        const result = await apiRequest(

            "/api/appointments/" + id + "/cancel",

            "PATCH"
        );

        showMessage(result.message, true);

        // Refresh the list to display the updated status.
        await loadAppointments();

    } catch (error) {

        showMessage(error.message);

    } finally {

        button.disabled = false;
    }
}


// Initialise the page according to the current user role.
async function initialiseAppointments() {

    try {

        currentUser = await apiRequest("/api/session");

        // Guests must log in before viewing appointments.
        if (!currentUser.authenticated) {

            window.location.href = "/login.html";

            return;
        }

        // Restrict the page to supported account roles.
        if (
            !["customer", "provider"].includes(
                currentUser.role
            )
        ) {

            showMessage("Access denied.");

            return;
        }

        const dashboard = dashboardPage(
            currentUser.role
        );

        // Set the correct navigation destination.
        document.getElementById("logo")
            .href = dashboard;

        document.getElementById("dashboard-link")
            .href = dashboard;

        // Change the heading according to the user role.
        document.getElementById("page-title")
            .textContent =

                currentUser.role === "customer"

                    ? "My Appointments"

                    : "Customer Appointments";

        document.getElementById("appointment-list")
            .hidden = false;

        await loadAppointments();

    } catch (error) {

        showMessage(error.message);
    }
}


// Load appointments when the page opens.
initialiseAppointments();