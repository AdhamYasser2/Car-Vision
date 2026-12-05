const carId = new URLSearchParams(window.location.search).get("id");

let selectedCar = null;

carsReady.then(function () {

    selectedCar = cars.find(function (car) {
        return car.id === Number(carId);
    });

    if (!selectedCar) {

        document.querySelector(".details-section").innerHTML =
            "<h2>Car not found!</h2>";

        return;
    }

    document.getElementById("carImage").src = selectedCar.image;

    document.getElementById("carName").textContent =
        selectedCar.brand + " " + selectedCar.model;

    document.getElementById("carCategory").textContent =
        selectedCar.category;

    document.getElementById("carPrice").textContent =
        "EGP " + selectedCar.price.toLocaleString("en-US");

    document.getElementById("carYear").textContent =
        selectedCar.year;

    document.getElementById("carHorsepower").textContent =
        selectedCar.horsepower;

    document.getElementById("carTransmission").textContent =
        selectedCar.transmission;

    let engineLabel = document.getElementById("engineLabel");
    let carEngine = document.getElementById("carEngine");

    if (selectedCar.category === "Electric") {

        engineLabel.textContent = "Battery Capacity";

        carEngine.textContent = selectedCar.batteryCapacity;

    } else {

        engineLabel.textContent = "Engine Capacity";

        carEngine.textContent = selectedCar.engine;

    }

    document.getElementById("carDescription").textContent =
        "Discover more about this " + selectedCar.brand + " " +
        selectedCar.model + " and book your test drive with CarVision.";

});


function bookTestDrive() {

    window.location.href = `test-drive.html?id=${carId}`;

}