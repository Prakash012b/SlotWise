const form = document.getElementById("service-form");


// Retrieve the logged-in provider's services.
async function loadServices() {

    try {

        const services = await apiRequest(
            "/api/provider/services"
        );

        const list = document.getElementById("service-list");

        list.replaceChildren();

        if (services.length === 0) {

            list.textContent = "You have not added any services.";

            return;
        }

        services.forEach(service => {

            const column = document.createElement("div");
            column.className = "col-md-4";

            const card = document.createElement("div");
            card.className = "card p-3 mb-3";

            const title = document.createElement("h4");
            title.textContent = service.name;

            const details = document.createElement("p");

            details.textContent =
                service.category + " | " +
                service.duration_minutes + " minutes | €" +
                Number(service.price).toFixed(2);

            const description = document.createElement("p");
            description.textContent = service.description || "";

            const editButton = document.createElement("button");

            editButton.textContent = "Edit";
            editButton.className = "btn btn-primary mb-2";

            editButton.onclick = () => editService(service);

            const deleteButton = document.createElement("button");

            deleteButton.textContent = "Delete";
            deleteButton.className = "btn btn-danger";

            deleteButton.onclick = () => deleteService(service.id);

            card.append(
                title,
                details,
                description,
                editButton,
                deleteButton
            );

            column.appendChild(card);
            list.appendChild(column);

        });

    } catch (error) {

        showMessage(error.message);
    }
}


// Fill the form with existing service details.
function editService(service) {

    document.getElementById("service-id").value = service.id;

    document.getElementById("name").value = service.name;

    document.getElementById("category").value = service.category;

    document.getElementById("duration").value =
        service.duration_minutes;

    document.getElementById("price").value = service.price;

    document.getElementById("description").value =
        service.description || "";

    document.getElementById("form-title").textContent =
        "Edit Service";

    window.scrollTo(0, 0);
}


// Reset the form after saving or cancelling an edit.
function clearForm() {

    form.reset();

    document.getElementById("service-id").value = "";

    document.getElementById("form-title").textContent =
        "Add Service";
}


// Create or update a service.
form.addEventListener("submit", async function(event) {

    event.preventDefault();

    const id = document.getElementById("service-id").value;

    const data = {

        name: document.getElementById("name").value,

        category: document.getElementById("category").value,

        duration_minutes:
            Number(document.getElementById("duration").value),

        price: document.getElementById("price").value,

        description:
            document.getElementById("description").value
    };

    try {

        let result;

        if (id) {

            result = await apiRequest(
                "/api/services/" + id,
                "PUT",
                data
            );

        } else {

            result = await apiRequest(
                "/api/services",
                "POST",
                data
            );
        }

        showMessage(result.message, true);

        clearForm();

        await loadServices();

    } catch (error) {

        showMessage(error.message);
    }
});


// Delete a service after confirmation.
async function deleteService(id) {

    if (!confirm("Are you sure you want to delete this service?")) {
        return;
    }

    try {

        const result = await apiRequest(
            "/api/services/" + id,
            "DELETE"
        );

        showMessage(result.message, true);

        clearForm();

        await loadServices();

    } catch (error) {

        showMessage(error.message);
    }
}


document.getElementById("clear-form")
    .addEventListener("click", clearForm);


// Verify the user's role before displaying the page.
async function initialisePage() {

    try {

        const user = await requireRole("provider");

        if (!user) {
            return;
        }

        document.getElementById("provider-content").hidden = false;

        await loadServices();

    } catch (error) {

        showMessage(error.message);
    }
}

initialisePage();