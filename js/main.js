// Explore Cars Function

function exploreCars() {
    window.location.href = "cars.html";
}


// Cars Data

let cars = [

    {
        id: 1,
        brand: "Nissan",
        model: "Sunny",
        category: "Sedan",
        price: 800000,
        year: 2026,
        image: "images/sunny.png",
        engine: "1500 CC",
        horsepower: "108 HP",
        transmission: "Automatic",
    },

    {
        id: 2,
        brand: "Hyundai",
        model: "Accent RB",
        category: "Sedan",
        price: 780000,
        year: 2026,
        image: "images/accent.png",
        engine: "1600 CC",
        horsepower: "125 HP",
        transmission: "Automatic",
    },

    {
        id: 3,
        brand: "BYD",
        model: "Atto 3",
        category: "Electric",
        price: 1683400,
        year: 2026,
        image: "images/atto.png",
        batteryCapacity: "60.5 KWH",
        horsepower: "201 HP",
        transmission: "Automatic",
    },

    {
        id: 4,
        brand: "Chery",
        model: "Arrizo 5",
        category: "Sedan",
        price: 700000,
        year: 2026,
        image: "images/arrizo.png",
        engine: "1500 CC",
        horsepower: "115 HP",
        transmission: "Automatic",
    },

    {
        id: 5,
        brand: "MG",
        model: "7",
        category: "Sedan",
        price: 1750000,
        year: 2026,
        image: "images/mg.png",
        engine: "1500 CC",
        horsepower: "185 HP",
        transmission: "Automatic",
    },

    {
        id: 6,
        brand: "Chery",
        model: "Tiggo 4 Pro",
        category: "SUV",
        price: 950000,
        year: 2026,
        image: "images/tiggo.png",
        engine: "1500 CC",
        horsepower: "111 HP",
        transmission: "Automatic",
    },

    {
        id: 7,
        brand: "Hyundai",
        model: "Tucson",
        category: "SUV",
        price: 1500000,
        year: 2026,
        image: "images/tucson.png",
        engine: "1600 CC",
        horsepower: "180 HP",
        transmission: "Automatic",
    },

    {
        id: 8,
        brand: "GAC",
        model: "Empow",
        category: "Sport",
        price: 1095000,
        year: 2027,
        image: "images/empow.png",
        engine: "1500 CC",
        horsepower: "170 HP",
        transmission: "Automatic",

    },

    {
        id: 9,
        brand: "BYD",
        model: "Song Plus",
        category: "Electric",
        price: 1500000,
        year: 2026,
        image: "images/song plus.png",
        batteryCapacity: "87.04 KWH",
        horsepower: "218 HP",
        transmission: "Automatic",
    }

];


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

    let filteredCars = cars.filter(function(car) {

        let matchesSearch =
            car.brand.toLowerCase().includes(searchValue) ||
            car.model.toLowerCase().includes(searchValue);

        let matchesCategory =
            categoryValue === "all" || car.category === categoryValue;

        return matchesSearch && matchesCategory;

    });


    container.innerHTML = "";


    // Check if cars exist

    if (filteredCars.length === 0) {

        container.innerHTML = "<p class='no-cars'>No cars found.</p>";

        return;
    }


    // Create Car Cards

    filteredCars.forEach(function(car) {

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

    displayCars();

}
// Hero Cars Slideshow

let currentHeroCar = 0;

function startHeroSlideshow() {

    const heroImage = document.getElementById("heroCarImage");

    if (!heroImage) return;

    // Show the first car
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
}

startHeroSlideshow();