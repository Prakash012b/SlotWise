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

            column.appendChild(card);

            serviceList.appendChild(column);
        });

    } catch (error) {

        serviceList.replaceChildren();

        showMessage(error.message);
    }
}


// Display navigation based on the user's session.
async function loadNavigation() {

    const user = await apiRequest("/api/session");

    const navigation = document.getElementById("navigation");

    if (user.authenticated) {

        const dashboard = dashboardPage(user.role);

        navigation.innerHTML =
            `<a class="nav-link" href="${dashboard}">Dashboard</a>`;

        document.getElementById("logo").href = dashboard;

    } else {

        navigation.innerHTML = `
            <a class="nav-link" href="/">Home</a>
            <a class="nav-link" href="/login.html">Login</a>
            <a class="nav-link" href="/register.html">Register</a>
        `;
    }
}


loadServices();

loadNavigation().catch(error => showMessage(error.message));