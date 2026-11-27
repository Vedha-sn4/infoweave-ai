
document.addEventListener("DOMContentLoaded", async () => {
    console.log("Initializing InfoWeave AI...");

    // Initialize dashboard interface
    initializeDashboard();

    // Check backend connection
    try {
        await checkBackendHealth();
        console.log("Backend connection successful.");
    } catch (error) {
        console.error("Backend connection failed:", error);
    }

});
