// Get Selected Car ID from URL

const bookingCarId = new URLSearchParams(window.location.search).get("id");


// Find Selected Car

const bookingCar = cars.find(function(car) {
    return car.id === Number(bookingCarId);
});


// Display Selected Car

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


// Prevent Selecting Past Dates

let today = new Date();

let localDate = new Date(
    today.getTime() - today.getTimezoneOffset() * 60000
).toISOString().split("T")[0];

document.getElementById("testDate").min = localDate;


// Handle Booking Form

const testDriveForm = document.getElementById("testDriveForm");

testDriveForm.addEventListener("submit", function(event) {

    event.preventDefault();

    let customerName = document.getElementById("customerName").value;

    let testDate = document.getElementById("testDate").value;

    let testTime = document.getElementById("testTime").value;

    let showroom = document.getElementById("showroom").value;

    let message = document.getElementById("bookingMessage");


    if (!bookingCar) {

        message.textContent = "Please select a valid car.";

        message.style.color = "#f87171";

        return;
    }


    message.textContent =
        "Your test drive request has been submitted! " +
        "Thank you, " + customerName + ".";

    message.style.color = "#4ade80";


    console.log("Test Drive Booking:");

    console.log("Car:", bookingCar.brand, bookingCar.model);

    console.log("Customer:", customerName);

    console.log("Date:", testDate);

    console.log("Time:", testTime);

    console.log("Showroom:", showroom);

});