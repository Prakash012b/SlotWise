async function loadServices() {

    const serviceList = document.getElementById("service-list");

    try {

        // Retrieve services from the REST API.
        const services = await apiRequest("/api/services");

        serviceList.replaceChildren();

        if (services.length === 0) {
            serviceList.textContent = "No services available.";
            return;
        }

        services.forEach(service => {

            const column = document.createElement("div");
            column.className = "col-md-4";

            const card = document.createElement("div");
            card.className = "card p-3";

            const name = document.createElement("h4");
            name.textContent = service.name;

            const category = document.createElement("p");
            category.textContent = "Category: " + service.category;

            const duration = document.createElement("p");
            duration.textContent =
                "Duration: " + service.duration_minutes + " minutes";

            const price = document.createElement("p");
            price.textContent =
                "Price: €" + Number(service.price).toFixed(2);

            const description = document.createElement("p");
            description.textContent = service.description || "";

            card.append(
                name,
                category,
                duration,
                price,
                description
            );

            // Create a link to the appointment booking page.
            const bookButton = document.createElement("a");

            bookButton.textContent = "Book Appointment";

            bookButton.className = "btn btn-primary mt-2";

            // Include the selected service ID in the page URL.
            bookButton.href =
                "/book_appointment.html?id=" + service.id;

            // Add the booking button to the service card.
            card.appendChild(bookButton);
            column.appendChild(card);

            serviceList.appendChild(column);
        });

    } catch (error) {

        serviceList.replaceChildren();

        showMessage(error.message);
    }
}


// Display navigation according to the user's login status.
async function loadNavigation() {

    const navigation = document.getElementById("navigation");

    const logo = document.getElementById("logo");

    try {

        // Retrieve the current user's session information.
        const user = await apiRequest("/api/session");

        if (user.authenticated) {

            // Select the correct dashboard for the user's role.
            const dashboard = dashboardPage(user.role);

            // The logo returns the user to their dashboard.
            logo.href = dashboard;

            // Display navigation for authenticated users.
            navigation.innerHTML = `
                <a class="nav-link text-white"
                   href="${dashboard}">
                    Dashboard
                </a>

                <button type="button"
                        class="btn btn-light btn-sm"
                        onclick="logout()">
                    Logout
                </button>
            `;

        } else {

            // Guests return to the public homepage.
            logo.href = "/index.html";

            // Display navigation for unauthenticated users.
            navigation.innerHTML = `
                <a class="nav-link text-white"
                   href="/index.html">
                    Home
                </a>

                <a class="nav-link text-white"
                   href="/login.html">
                    Login
                </a>

                <a class="nav-link text-white"
                   href="/register.html">
                    Register
                </a>
            `;
        }

    } catch (error) {

        showMessage(error.message);
    }
}


loadServices();

loadNavigation().catch(error => showMessage(error.message));