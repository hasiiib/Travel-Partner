(() => {
  "use strict";

  const mapElement = document.getElementById("trip-map");
  const form = document.getElementById("trip-form");
  if (!mapElement || !form || !window.L) return;

  const status = document.getElementById("route-status");
  const summary = document.getElementById("route-summary");
  const csrf = form.querySelector('input[name="csrf_token"]')?.value || "";
  const map = L.map(mapElement, { scrollWheelZoom: false }).setView([23.7806, 90.4070], 11);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);

  const routeLayer = L.geoJSON(null, {
    style: { color: "#72dfc1", weight: 5, opacity: 0.9 }
  }).addTo(map);
  const markerLayer = L.layerGroup().addTo(map);
  const geocodeCache = new Map();
  let refreshTimer = null;
  let requestSequence = 0;

  function selectedWaypoints() {
    return [...form.querySelectorAll(".route-location")]
      .filter((select) => select.value)
      .map((select) => ({
        id: select.value,
        label: select.options[select.selectedIndex].text.trim(),
        role: select.id === "origin_location_id"
          ? "Starting point"
          : select.id === "destination_location_id" ? "Final destination" : "Intermediate stop"
      }));
  }

  async function geocode(place) {
    if (geocodeCache.has(place.id)) return geocodeCache.get(place.id);
    const response = await fetch("/api/map/geocode?q=" + encodeURIComponent(place.label), {
      headers: { "Accept": "application/json" },
      credentials: "same-origin"
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Address search is unavailable.");
    if (!payload.results?.length) throw new Error("Could not find " + place.label + " on the map.");
    const point = payload.results[0];
    geocodeCache.set(place.id, point);
    return point;
  }

  function formatDistance(metres) {
    const value = Number(metres);
    if (!Number.isFinite(value)) return "—";
    return value >= 1000 ? (value / 1000).toFixed(1) + " km" : Math.round(value) + " m";
  }

  function formatDuration(seconds) {
    const value = Number(seconds);
    if (!Number.isFinite(value)) return "—";
    const minutes = Math.round(value / 60);
    return minutes >= 60 ? Math.floor(minutes / 60) + " hr " + (minutes % 60) + " min" : minutes + " min";
  }

  async function refreshRoute() {
    const sequence = ++requestSequence;
    const places = selectedWaypoints();
    routeLayer.clearLayers();
    markerLayer.clearLayers();
    summary.hidden = true;
    summary.textContent = "";

    if (places.length < 2) {
      status.textContent = "Choose a starting point and destination to preview the road route.";
      return;
    }
    if (places.length > 5) {
      status.textContent = "A route can contain at most five selected points.";
      return;
    }

    status.textContent = "Finding the selected places and calculating the road route…";
    try {
      const points = [];
      for (const place of places) {
        points.push({ place, point: await geocode(place) });
        if (sequence !== requestSequence) return;
      }
      const response = await fetch("/api/map/route", {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "Accept": "application/json",
          "X-CSRFToken": csrf
        },
        body: JSON.stringify({
          waypoints: points.map(({ point }) => ({ lat: point.lat, lon: point.lon })),
          mode: "drive"
        })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "Road routing is unavailable.");
      if (sequence !== requestSequence) return;

      routeLayer.addData(payload);
      points.forEach(({ place, point }, index) => {
        const popup = document.createElement("div");
        const heading = document.createElement("strong");
        heading.textContent = place.role;
        const label = document.createElement("div");
        label.textContent = place.label;
        popup.append(heading, label);
        L.marker([point.lat, point.lon]).bindPopup(popup).addTo(markerLayer);
      });
      const bounds = routeLayer.getBounds();
      if (bounds.isValid()) map.fitBounds(bounds.pad(0.12));
      const distance = payload.summary?.distance_m;
      const duration = payload.summary?.duration_s;
      summary.textContent = "Road distance: " + formatDistance(distance) + " · Estimated driving time: " + formatDuration(duration);
      summary.hidden = false;
      status.textContent = "Road route calculated for the selected locations.";
    } catch (error) {
      if (sequence !== requestSequence) return;
      status.textContent = error.message + " You can still review your selected locations, but no route preview is available.";
    }
  }

  form.querySelectorAll(".route-location").forEach((select) => {
    select.addEventListener("change", () => {
      window.clearTimeout(refreshTimer);
      refreshTimer = window.setTimeout(refreshRoute, 350);
    });
  });

  window.addEventListener("load", () => {
    window.setTimeout(() => {
      map.invalidateSize();
      refreshRoute();
    }, 150);
  });
})();
