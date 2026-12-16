(() => {
  "use strict";

  function parse(element, key) {
    const raw = element.dataset[key];
    return raw ? JSON.parse(raw) : null;
  }

  function coordinates(geometry) {
    if (!geometry) return [];
    if (geometry.type === "LineString") return geometry.coordinates || [];
    if (geometry.type === "MultiLineString") return (geometry.coordinates || []).flat();
    return [];
  }

  function popupContent(label) {
    const node = document.createElement("div");
    node.textContent = label;
    return node;
  }

  function addEndpointMarker(map, pair, label, style) {
    if (!Array.isArray(pair) || pair.length < 2) return;
    L.circleMarker([pair[1], pair[0]], style)
      .bindPopup(popupContent(label))
      .addTo(map);
  }

  function initialize(element) {
    try {
      const ownRoute = parse(element, "ownRoute") || parse(element, "routeGeometry");
      const candidateRoute = parse(element, "candidateRoute");
      const matchPoint = parse(element, "matchPoint");
      if (!ownRoute) throw new Error("No saved road route is available.");

      // A map needs a view before vector layers are added; Leaflet otherwise
      // throws while sizing the renderer. fitBounds below replaces this view.
      const map = L.map(element, { scrollWheelZoom: false }).setView([23.7806, 90.407], 12);
      const tileUrl = element.dataset.tileUrl || "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
      const tileAttribution = element.dataset.tileAttribution || '&copy; OpenStreetMap contributors';
      L.tileLayer(tileUrl, { maxZoom: 19, attribution: tileAttribution }).addTo(map);

      const bounds = L.latLngBounds([]);
      const ownCoordinates = coordinates(ownRoute);
      const ownLayer = L.geoJSON({ type: "Feature", geometry: ownRoute, properties: {} }, {
        style: { color: "#20bfa6", weight: 5, opacity: 0.9 }
      }).addTo(map);
      if (ownLayer.getBounds().isValid()) bounds.extend(ownLayer.getBounds());
      addEndpointMarker(map, ownCoordinates[0], element.dataset.ownStartLabel || "Shared starting point", {
        radius: 6, color: "#0f766e", fillColor: "#5eead4", fillOpacity: 1
      });
      addEndpointMarker(map, ownCoordinates[ownCoordinates.length - 1], element.dataset.ownEndLabel || "Your destination", {
        radius: 6, color: "#0f766e", fillColor: "#20bfa6", fillOpacity: 1
      });

      if (candidateRoute) {
        const candidateCoordinates = coordinates(candidateRoute);
        const candidateLayer = L.geoJSON({ type: "Feature", geometry: candidateRoute, properties: {} }, {
          style: { color: "#e39a35", weight: 5, opacity: 0.9, dashArray: "7 5" }
        }).addTo(map);
        if (candidateLayer.getBounds().isValid()) bounds.extend(candidateLayer.getBounds());
        addEndpointMarker(map, candidateCoordinates[0], "Candidate shared starting point", {
          radius: 5, color: "#92400e", fillColor: "#fcd34d", fillOpacity: 1
        });
        addEndpointMarker(map, candidateCoordinates[candidateCoordinates.length - 1], element.dataset.candidateEndLabel || "Candidate destination", {
          radius: 6, color: "#92400e", fillColor: "#f59e0b", fillOpacity: 1
        });
      }

      if (Array.isArray(matchPoint) && matchPoint.length === 2) {
        L.circleMarker([matchPoint[0], matchPoint[1]], {
          radius: 8, color: "#7c3aed", weight: 3, fillColor: "#c4b5fd", fillOpacity: 1
        }).bindPopup(popupContent(element.dataset.matchLabel || "Destination near the other route")).addTo(map);
        bounds.extend([matchPoint[0], matchPoint[1]]);
      }

      if (bounds.isValid()) map.fitBounds(bounds.pad(0.15));
      window.setTimeout(() => map.invalidateSize(), 120);
    } catch (error) {
      element.textContent = error.message;
      element.classList.add("route-map-error");
    }
  }

  window.addEventListener("load", () => {
    document.querySelectorAll(".route-map").forEach(initialize);
  });
})();
