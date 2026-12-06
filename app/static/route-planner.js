(() => {
  "use strict";

  const mapElement = document.getElementById("trip-map");
  const form = document.getElementById("trip-form");
  if (!mapElement || !form || !window.L) return;

  const status = document.getElementById("route-status");
  const summary = document.getElementById("route-summary");
  const locationStatus = document.getElementById("location-add-status");
  const addressInput = document.getElementById("location-search-query");
  const addAddressButton = document.getElementById("add-address");
  const searchResults = document.getElementById("location-search-results");
  const mapTarget = document.getElementById("map-target");
  const csrf = form.querySelector('input[name="csrf_token"]')?.value || "";
  const vehicleMode = document.getElementById("vehicle_mode");
  const ownVehicle = form.querySelector('input[name="offering_own_vehicle"]');
  function syncVehicleOwnership() {
    if (!vehicleMode || !ownVehicle) return;
    const passengerOnly = ["rickshaw", "bus"].includes(vehicleMode.value);
    ownVehicle.disabled = passengerOnly;
    if (passengerOnly) ownVehicle.checked = false;
  }
  vehicleMode?.addEventListener("change", syncVehicleOwnership);
  syncVehicleOwnership();
  const map = L.map(mapElement, { scrollWheelZoom: false, maxBoundsViscosity: 1 }).setView([23.7806, 90.4070], 12);
  const dhakaBounds = L.latLngBounds([23.6691869360, 90.3289078340], [23.9006933880, 90.5119809920]);
  map.setMaxBounds(dhakaBounds.pad(0.04));
  const tileUrl = mapElement.dataset.tileUrl || "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
  const tileAttribution = mapElement.dataset.tileAttribution || '&copy; OpenStreetMap contributors';
  L.tileLayer(tileUrl, { maxZoom: 19, attribution: tileAttribution }).addTo(map);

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
      .map((select) => {
        const option = select.options[select.selectedIndex];
        const hasPoint = option.dataset.lat !== "" && option.dataset.lon !== ""
          && option.dataset.lat !== undefined && option.dataset.lon !== undefined;
        return {
          id: select.value,
          label: option.text.trim(),
          point: hasPoint ? { lat: Number(option.dataset.lat), lon: Number(option.dataset.lon) } : null,
          role: select.id === "origin_location_id"
            ? "Starting point"
            : select.id === "destination_location_id" ? "Final destination" : "Intermediate stop"
        };
      });
  }

  async function geocode(place) {
    if (place.point && Number.isFinite(place.point.lat) && Number.isFinite(place.point.lon)) {
      return place.point;
    }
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

  async function saveLocation(payload) {
    const targetId = mapTarget.value;
    const target = document.getElementById(targetId);
    if (!target) throw new Error("Choose which trip point this place should replace.");
    locationStatus.textContent = "Resolving and saving the selected Dhaka place…";
    const response = await fetch("/api/map/locations", {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-CSRFToken": csrf
      },
      body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "The selected place could not be saved.");

    let option = [...target.options].find((item) => item.value === String(result.location_id));
    if (!option) {
      option = document.createElement("option");
      option.value = String(result.location_id);
      target.append(option);
    }
    option.textContent = result.label;
    option.dataset.lat = String(result.lat);
    option.dataset.lon = String(result.lon);
    target.value = String(result.location_id);
    geocodeCache.set(String(result.location_id), { lat: result.lat, lon: result.lon });
    locationStatus.textContent = "Saved " + result.label + " and selected it as " + mapTarget.options[mapTarget.selectedIndex].text + ".";
    window.clearTimeout(refreshTimer);
    refreshRoute();
  }

  addressInput?.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      addAddressButton?.click();
    }
  });

  addAddressButton?.addEventListener("click", async () => {
    const query = addressInput.value.trim();
    if (!query) {
      locationStatus.textContent = "Enter a Dhaka place or landmark first.";
      return;
    }
    addAddressButton.disabled = true;
    searchResults?.replaceChildren();
    try {
      locationStatus.textContent = "Searching Dhaka places…";
      const response = await fetch("/api/map/geocode?q=" + encodeURIComponent(query), {
        headers: { "Accept": "application/json" },
        credentials: "same-origin"
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "Place search is unavailable.");
      const places = payload.results || [];
      if (!places.length) {
        locationStatus.textContent = "No matching place was found inside the Dhaka service area. Try a more specific name.";
        return;
      }
      places.forEach((place) => {
        const option = document.createElement("button");
        option.type = "button";
        option.className = "place-suggestion";
        option.setAttribute("role", "option");
        option.textContent = place.label;
        option.addEventListener("click", async () => {
          option.disabled = true;
          searchResults?.replaceChildren();
          try {
            await saveLocation({ lat: place.lat, lon: place.lon });
            addressInput.value = "";
          } catch (error) {
            locationStatus.textContent = error.message;
          } finally {
            option.disabled = false;
          }
        });
        searchResults?.append(option);
      });
      locationStatus.textContent = "Select the exact place you mean. The app will confirm its readable address before saving.";
    } catch (error) {
      locationStatus.textContent = error.message;
    } finally {
      addAddressButton.disabled = false;
    }
  });

  map.on("click", (event) => {
    const popup = document.createElement("div");
    const message = document.createElement("p");
    message.textContent = "Use this map point as " + mapTarget.options[mapTarget.selectedIndex].text + "?";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary-link";
    button.textContent = "Confirm this point";
    button.addEventListener("click", async () => {
      button.disabled = true;
      map.closePopup();
      try {
        await saveLocation({ lat: event.latlng.lat, lon: event.latlng.lng });
      } catch (error) {
        locationStatus.textContent = error.message;
      }
    });
    popup.append(message, button);
    L.popup().setLatLng(event.latlng).setContent(popup).openOn(map);
  });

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
      status.textContent = "Choose a starting point and destination to preview the road route. You can search or click the map to add places.";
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
      points.forEach(({ place, point }) => {
        const popup = document.createElement("div");
        const heading = document.createElement("strong");
        heading.textContent = place.role;
        const label = document.createElement("div");
        label.textContent = place.label;
        popup.append(heading, label);
        L.circleMarker([point.lat, point.lon], {
          radius: 6, color: "#0f766e", fillColor: "#5eead4", fillOpacity: 1, weight: 2
        }).bindPopup(popup).addTo(markerLayer);
      });
      const bounds = routeLayer.getBounds();
      if (bounds.isValid()) map.fitBounds(bounds.pad(0.12));
      const distance = payload.summary?.distance_m;
      const duration = payload.summary?.duration_s;
      summary.textContent = "Road distance: " + formatDistance(distance) + " · Estimated driving time: " + formatDuration(duration);
      summary.hidden = false;
      status.textContent = "Road route calculated for the selected locations. Click the map to add or replace a point.";
    } catch (error) {
      if (sequence !== requestSequence) return;
      status.textContent = error.message + " You can still save the trip, but route preview is unavailable.";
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
