// Store chart instances
let statusChart = null;
let typeChart = null;
let channelChart = null;
let providerChart = null;


// Fetch appointment statistics from Flask API
async function loadDashboard() {

    const message = document.getElementById("dashboardMessage");

    message.textContent = "Loading appointment statistics...";

    try {

        const response = await fetch(
            "/api/v1/admin/appointment-statistics"
        );

        if (!response.ok) {
            throw new Error("Unable to fetch appointment statistics");
        }

        const result = await response.json();

        if (result.status !== "success") {
            throw new Error("Statistics API returned an error");
        }

        const statistics = result.statistics;

        // Update summary cards
        updateSummaryCards(statistics);

        // Update charts
        updateCharts(statistics);

        message.textContent = "Appointment statistics loaded successfully.";

        document.getElementById("lastUpdated").textContent =
            "Last Updated: " + new Date().toLocaleString();

    }

    catch (error) {

        console.error("Dashboard Error:", error);

        message.textContent =
            "Unable to load appointment statistics. Please try again.";

    }

}


// Update summary cards
function updateSummaryCards(statistics) {

    const status = statistics.by_status || {};

    document.getElementById("totalAppointments").textContent =
        statistics.total_appointments || 0;

    document.getElementById("bookedAppointments").textContent =
        status.booked || 0;

    document.getElementById("cancelledAppointments").textContent =
        status.cancelled || 0;

    document.getElementById("noShowAppointments").textContent =
        status.no_show || status.noshow || 0;

}


// Update all four charts
function updateCharts(statistics) {

    // Destroy old charts before refreshing
    if (statusChart) statusChart.destroy();
    if (typeChart) typeChart.destroy();
    if (channelChart) channelChart.destroy();
    if (providerChart) providerChart.destroy();


    // 1. Appointments by Status
    const statusData = statistics.by_status || {};

    statusChart = new Chart(
        document.getElementById("statusChart"),
        {
            type: "pie",

            data: {
                labels: Object.keys(statusData),

                datasets: [{
                    data: Object.values(statusData),
                    backgroundColor: [
                        "#2196F3",
                        "#F44336",
                        "#4CAF50",
                        "#FF9800"
                    ]
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        }
    );


    // 2. Appointments by Type
    const typeData = statistics.by_type || {};

    typeChart = new Chart(
        document.getElementById("typeChart"),
        {
            type: "bar",

            data: {
                labels: Object.keys(typeData),

                datasets: [{
                    label: "Appointments",
                    data: Object.values(typeData),
                    backgroundColor: "#2196F3"
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                }
            }
        }
    );


    // 3. Appointments by Booking Channel
    const channelData = statistics.by_channel || {};

    channelChart = new Chart(
        document.getElementById("channelChart"),
        {
            type: "doughnut",

            data: {
                labels: Object.keys(channelData),

                datasets: [{
                    data: Object.values(channelData),
                    backgroundColor: [
                        "#673AB7",
                        "#009688",
                        "#FF9800",
                        "#E91E63"
                    ]
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        }
    );


    // 4. Appointments by Provider
    const providerData = statistics.by_provider || [];

    providerChart = new Chart(
        document.getElementById("providerChart"),
        {
            type: "bar",

            data: {
                labels: providerData.map(
                    provider => provider.provider_name
                ),

                datasets: [{
                    label: "Appointments",
                    data: providerData.map(
                        provider => provider.appointment_count
                    ),
                    backgroundColor: "#009688"
                }]
            },

            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,

                scales: {
                    x: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                }
            }
        }
    );

}


// Refresh button
document.getElementById("refreshButton").addEventListener(
    "click",
    loadDashboard
);


// Load dashboard when page opens
document.addEventListener(
    "DOMContentLoaded",
    loadDashboard
);