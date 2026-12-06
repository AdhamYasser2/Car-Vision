// API Settings

// Same origin when Flask serves the site, local API when the HTML is opened
// straight from disk.
const API_URL = window.location.protocol === "file:"
    ? "http://127.0.0.1:5001/api/v1"
    : "/api/v1";


// Get HTML Elements

const signupTab = document.getElementById("signupTab");
const loginTab = document.getElementById("loginTab");

const signupForm = document.getElementById("signupForm");
const loginForm = document.getElementById("loginForm");


// Switch to Sign Up

signupTab.addEventListener("click", function () {

    signupForm.classList.remove("hidden");
    loginForm.classList.add("hidden");

    signupTab.classList.add("active");
    loginTab.classList.remove("active");

});


// Switch to Login

loginTab.addEventListener("click", function () {

    loginForm.classList.remove("hidden");
    signupForm.classList.add("hidden");

    loginTab.classList.add("active");
    signupTab.classList.remove("active");

});


// Show a message

function showMessage(element, text, color) {
    element.textContent = text;
    element.style.color = color;
}


// Sign Up Form

signupForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    let message = document.getElementById("signupMessage");

    let password = document.getElementById("signupPassword").value;

    let confirmPassword = document.getElementById("confirmPassword").value;

    if (password !== confirmPassword) {
        showMessage(message, "Passwords do not match!", "#f87171");
        return;
    }

    try {

        let response = await fetch(API_URL + "/auth/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                full_name: document.getElementById("fullName").value,
                email: document.getElementById("signupEmail").value,
                password: password
            })
        });

        let data = await response.json();

        if (response.ok) {
            showMessage(message, "Account created! You can log in now.", "#4ade80");
            signupForm.reset();
        } else {
            showMessage(message, data.error, "#f87171");
        }

    } catch (error) {
        showMessage(message, "Server is not reachable.", "#f87171");
    }

});


// Login Form

loginForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    let message = document.getElementById("loginMessage");

    try {

        let response = await fetch(API_URL + "/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                email: document.getElementById("loginEmail").value,
                password: document.getElementById("loginPassword").value
            })
        });

        let data = await response.json();

        if (response.ok) {
            localStorage.setItem("token", data.token);
            localStorage.setItem("user", JSON.stringify(data.user));
            showMessage(message, "Welcome back, " + data.user.full_name + "!", "#4ade80");
            setTimeout(function () {
                window.location.href = "cars.html";
            }, 1000);
        } else {
            showMessage(message, data.error, "#f87171");
        }

    } catch (error) {
        showMessage(message, "Server is not reachable.", "#f87171");
    }

});