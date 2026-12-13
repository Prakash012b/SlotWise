const registerForm = document.getElementById("register-form");

const loginForm = document.getElementById("login-form");


// Registration form.
if (registerForm) {

    registerForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const formData = new FormData(registerForm);

        const data = Object.fromEntries(formData);

        try {

            const result = await apiRequest(
                "/api/register",
                "POST",
                data
            );

            showMessage(result.message, true);

            setTimeout(() => {
                window.location.href = "/login.html";
            }, 1000);

        } catch (error) {

            showMessage(error.message);
        }
    });
}


// Login form.
if (loginForm) {

    loginForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const formData = new FormData(loginForm);

        const data = Object.fromEntries(formData);

        try {

            const result = await apiRequest(
                "/api/login",
                "POST",
                data
            );

            window.location.href = dashboardPage(result.role);

        } catch (error) {

            showMessage(error.message);
        }
    });
}