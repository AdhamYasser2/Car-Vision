// API Settings

// Same origin when Flask serves the site, local API when the HTML is opened
// straight from disk.
const API_URL = window.location.protocol === "file:"
    ? "http://127.0.0.1:5001/api/v1"
    : "/api/v1";


// Explore Cars Function

function exploreCars() {
    window.location.href = "cars.html";
}


// Cars Data (loaded from the backend)

let cars = [];

const carsReady = fetch(API_URL + "/cars?per_page=50")
    .then(function (response) {
        return response.json();
    })
    .then(function (result) {
        cars = result.data;
    })
    .catch(function () {
        cars = [];
    });


// Display Cars

function displayCars() {

    let container = document.getElementById("carsContainer");

    let searchInput = document.getElementById("searchInput");
    let categoryFilter = document.getElementById("categoryFilter");

    if (!container || !searchInput || !categoryFilter) {
        return;
    }

    let searchValue = searchInput.value.toLowerCase().trim();

    let categoryValue = categoryFilter.value;

    let filteredCars = cars.filter(function (car) {

        let matchesSearch =
            car.brand.toLowerCase().includes(searchValue) ||
            car.model.toLowerCase().includes(searchValue);

        let matchesCategory =
            categoryValue === "all" || car.category === categoryValue;

        return matchesSearch && matchesCategory;

    });

    container.innerHTML = "";

    if (filteredCars.length === 0) {

        container.innerHTML = "<p class='no-cars'>No cars found.</p>";

        return;
    }

    filteredCars.forEach(function (car) {

        container.innerHTML += `

            <div class="car-card">

                <img src="${car.image}" alt="${car.brand} ${car.model}">

                <div class="car-info">

                    <span class="car-category">${car.category}</span>

                    <h2>${car.brand} ${car.model}</h2>

                    <p>Year: ${car.year}</p>

                    <p class="car-price">
                        EGP ${car.price.toLocaleString("en-US")}
                    </p>

                    <button onclick="viewCar(${car.id})">
                        View Details
                    </button>

                </div>

            </div>

        `;

    });

}


// View Car Details

function viewCar(id) {
    window.location.href = `car-details.html?id=${id}`;
}

// Load Cars When Page Opens

if (document.getElementById("carsContainer")) {

    carsReady.then(displayCars);

}


// Hero Cars Slideshow

let currentHeroCar = 0;

function startHeroSlideshow() {

    const heroImage = document.getElementById("heroCarImage");

    if (!heroImage) return;

    carsReady.then(function () {

        if (cars.length === 0) return;

        heroImage.src = cars[0].image;

        setInterval(function () {

            heroImage.classList.add("changing");

            setTimeout(function () {

                currentHeroCar++;

                if (currentHeroCar >= cars.length) {
                    currentHeroCar = 0;
                }

                heroImage.src = cars[currentHeroCar].image;

                heroImage.classList.remove("changing");

            }, 600);

        }, 3500);

    });
}

startHeroSlideshow();