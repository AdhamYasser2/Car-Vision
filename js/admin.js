// Same origin when Flask serves the site, local API when the HTML is opened
// straight from disk.
const API_URL = window.location.protocol === "file:"
    ? "http://127.0.0.1:5001/api/v1"
    : "/api/v1";

const adminToken = localStorage.getItem("token");

const adminMessage = document.getElementById("adminMessage");


async function adminFetch(path, options) {

    options = options || {};

    options.headers = Object.assign({
        "Content-Type": "application/json",
        "Authorization": "Bearer " + adminToken
    }, options.headers);

    return fetch(API_URL + path, options);
}


function drawChart(canvasId, title, rows, labelKey) {

    new Chart(document.getElementById(canvasId), {
        type: "bar",
        data: {
            labels: rows.map(function (r) { return r[labelKey]; }),
            datasets: [{
                label: title,
                data: rows.map(function (r) { return r.total; }),
                backgroundColor: "#00D4FF"
            }]
        },
        options: {
            plugins: { legend: { labels: { color: "#fff" } } },
            scales: {
                x: { ticks: { color: "#9bb3d0" } },
                y: { ticks: { color: "#9bb3d0", precision: 0 }, beginAtZero: true }
            }
        }
    });
}


async function loadStats() {

    let response = await adminFetch("/admin/stats");

    if (!response.ok) {
        adminMessage.textContent = "Admin access only. Please log in with an admin account.";
        return false;
    }

    let data = await response.json();

    document.getElementById("statUsers").textContent = data.totals.users;
    document.getElementById("statCars").textContent = data.totals.cars;
    document.getElementById("statBookings").textContent = data.totals.bookings;
    document.getElementById("statReviews").textContent = data.totals.reviews;

    drawChart("statusChart", "Bookings by status", data.bookings_by_status, "status");
    drawChart("showroomChart", "Bookings by showroom", data.bookings_by_showroom, "name");
    drawChart("categoryChart", "Cars by category", data.cars_by_category, "name");

    return true;
}


async function loadBookings() {

    let response = await adminFetch("/bookings");

    let bookings = await response.json();

    let body = document.getElementById("bookingsBody");

    body.innerHTML = "";

    bookings.forEach(function (b) {

        let options = ["pending", "confirmed", "completed", "cancelled"].map(function (s) {
            return `<option value="${s}" ${s === b.status ? "selected" : ""}>${s}</option>`;
        }).join("");

        body.innerHTML += `
            <tr>
                <td>${b.id}</td>
                <td>${b.car}</td>
                <td>${b.showroom}</td>
                <td>${b.test_date}</td>
                <td>${b.test_time}</td>
                <td><select onchange="changeStatus(${b.id}, this.value)">${options}</select></td>
            </tr>`;
    });
}


async function changeStatus(id, status) {

    await adminFetch("/bookings/" + id + "/status", {
        method: "PATCH",
        body: JSON.stringify({ status: status })
    });

    location.reload();
}


loadStats().then(function (ok) {
    if (ok) loadBookings();
});