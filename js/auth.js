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


// Sign Up Form

signupForm.addEventListener("submit", function (event) {

    event.preventDefault();

    let password = document.getElementById("signupPassword").value;

    let confirmPassword = document.getElementById("confirmPassword").value;

    let message = document.getElementById("signupMessage");

    if (password !== confirmPassword) {

        message.textContent = "Passwords do not match!";
        message.style.color = "#f87171";

    } else {

        message.textContent = "Your information is valid!";
        message.style.color = "#4ade80";

    }

});


// Login Form

loginForm.addEventListener("submit", function (event) {

    event.preventDefault();

    let message = document.getElementById("loginMessage");

    message.textContent = "Login form is ready to connect to the backend.";

    message.style.color = "#00D4FF";

});