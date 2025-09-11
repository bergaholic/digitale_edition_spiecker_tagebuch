document.addEventListener('DOMContentLoaded', function () {
    // Initialize the map and set its view to a central point
    const map = L.map('map').setView([25, 0], 2); // Centered roughly between Europe and Africa

    // Add the OpenStreetMap tile layer
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    // Create a group for the markers to easily fit them in the view
    const markerGroup = L.featureGroup();

    // Loop through the places data provided by the Python script
    placesData.forEach(place => {
        if (place.lat && place.lon) {
            const marker = L.marker([place.lat, place.lon]);
            marker.bindPopup(place.popup);
            markerGroup.addLayer(marker);
        }
    });

    // Add the marker group to the map
    markerGroup.addTo(map);

    // Fit the map view to the bounds of all markers
    if (markerGroup.getLayers().length > 0) {
        map.fitBounds(markerGroup.getBounds().pad(0.1)); // pad adds some margin
    }
});