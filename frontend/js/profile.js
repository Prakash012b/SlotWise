// Retrieve the profile form.
const profileForm = document.getElementById(
    "profile-form"
);


// Retrieve the user's existing profile information.
async function loadProfile() {

    const profile = await apiRequest("/api/profile");

    // Display saved account details.
    document.getElementById("full-name").value =
        profile.full_name;

    document.getElementById("email").value =
        profile.email;

    document.getElementById("role").value =
        profile.role === "provider" ? "Provider" : "Customer";
}


// Handle profile form submission.
profileForm.addEventListener(
    "submit",
    async function(event) {

        // Prevent the default HTML form submission.
        event.preventDefault();

        // Collect the editable profile information.
        const data = {

            full_name: document.getElementById(
                "full-name"
            ).value.trim(),

            email: document.getElementById(
                "email"
            ).value.trim()

        };

        // Perform basic frontend validation.
        if (!data.full_name || !data.email) {

            showMessage("Please complete all fields.");

            return;
        }

        const button = profileForm.querySelector(
            'button[type="submit"]'
        );

        // Prevent repeated form submissions.
        button.disabled = true;

        try {

            // Send updated profile information to Flask.
            const result = await apiRequest(

                "/api/profile",

                "PUT",

                data

            );

            showMessage(result.message, true);

            // Reload the saved profile information.
            await loadProfile();

        } catch (error) {

            showMessage(error.message);

        } finally {

            button.disabled = false;
        }
    }
);


// Initialise the profile page.
async function initialiseProfile() {

    try {

        // Check whether the user is logged in.
        const user = await apiRequest("/api/session");

        if (!user.authenticated) {

            window.location.href = "/login.html";

            return;
        }

        // Restrict access to supported account roles.
        if (!["customer", "provider"].includes(user.role)) {

            showMessage("Invalid account role.");

            return;
        }

        // Set navigation based on the user's role.
        const dashboard = dashboardPage(user.role);

        document.getElementById("logo").href = dashboard;

        document.getElementById(
            "dashboard-link"
        ).href = dashboard;

        // Retrieve existing profile information.
        await loadProfile();

        // Display the profile after successful loading.
        document.getElementById(
            "profile-content"
        ).hidden = false;

    } catch (error) {

        showMessage(error.message);
    }
}


// Load the profile when the page opens.
initialiseProfile();