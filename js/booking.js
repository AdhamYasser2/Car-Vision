// Get Selected Car ID from URL

const bookingCarId = new URLSearchParams(window.location.search).get("id");

let bookingCar = null;


// Find and Display Selected Car

carsReady.then(function () {

    bookingCar = cars.find(function (car) {
        return car.id === Number(bookingCarId);
    });

    if (bookingCar) {

        document.getElementById("selectedCarName").textContent =
            bookingCar.brand + " " + bookingCar.model;

        document.getElementById("selectedCarPrice").textContent =
            "EGP " + bookingCar.price.toLocaleString("en-US");

    } else {

        document.getElementById("selectedCarName").textContent =
            "Car not found";

        document.getElementById("selectedCarPrice").textContent = "";

    }

});


// Prevent Selecting Past Dates

let today = new Date();

let localDate = new Date(
    today.getTime() - today.getTimezoneOffset() * 60000
).toISOString().split("T")[0];

document.getElementById("testDate").min = localDate;


// Handle Booking Form

const testDriveForm = document.getElementById("testDriveForm");

testDriveForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    let message = document.getElementById("bookingMessage");

    let token = localStorage.getItem("token");

    if (!token) {
        message.textContent = "Please log in first to book a test drive.";
        message.style.color = "#f87171";
        return;
    }

    if (!bookingCar) {
        message.textContent = "Please select a valid car.";
        message.style.color = "#f87171";
        return;
    }

    try {

        let response = await fetch(API_URL + "/bookings", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token
            },
            body: JSON.stringify({
                car_id: bookingCar.id,
                showroom: document.getElementById("showroom").value,
                test_date: document.getElementById("testDate").value,
                test_time: document.getElementById("testTime").value,
                phone: document.getElementById("customerPhone").value,
                special_requests: document.getElementById("specialRequests").value
            })
        });

        let data = await response.json();

        if (response.ok) {
            message.textContent = "Your test drive request has been submitted! Booking #" + data.id;
            message.style.color = "#4ade80";
            testDriveForm.reset();
        } else {
            message.textContent = data.error;
            message.style.color = "#f87171";
        }

    } catch (error) {
        message.textContent = "Server is not reachable.";
        message.style.color = "#f87171";
    }

});