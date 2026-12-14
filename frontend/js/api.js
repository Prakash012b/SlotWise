// Send requests to the Flask REST API.
async function apiRequest(url, method = "GET", data = null) {

    const options = {
        method: method,
        credentials: "same-origin",
        headers: {
            "Content-Type": "application/json"
        }
    };

    // Add a CSRF token for requests that change data.
    if (!["GET", "HEAD", "OPTIONS"].includes(method)) {

        const tokenResponse = await fetch("/api/csrf", {
            credentials: "same-origin"
        });

        if (!tokenResponse.ok) {
            throw new Error("Unable to obtain security token.");
        }

        const tokenData = await tokenResponse.json();

        options.headers["X-CSRFToken"] = tokenData.csrf_token;
    }

    if (data !== null) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);

    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.message || "Request failed.");
    }

    return result;
}


// Display feedback messages.
function showMessage(message, success = false) {

    const messageBox = document.getElementById("message");

    if (messageBox) {
        messageBox.textContent = message;

        messageBox.className = success
            ? "alert alert-success"
            : "alert alert-danger";
    }
}


// Return the correct dashboard page.
function dashboardPage(role) {

    if (role === "provider") {
        return "/provider_dashboard.html";
    }

    return "/customer_dashboard.html";
}


// Check the current login session.
async function requireRole(role) {

    const user = await apiRequest("/api/session");

    if (!user.authenticated) {
        window.location.href = "/login.html";
        return null;
    }

    if (user.role !== role) {
        window.location.href = dashboardPage(user.role);
        return null;
    }

    return user;
}


// Logout the current user.
async function logout() {

    try {
        await apiRequest("/api/logout", "POST");

        window.location.href = "/login.html";

    } catch (error) {
        showMessage(error.message);
    }
}