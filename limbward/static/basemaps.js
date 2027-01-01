/* global L */
/* exported streetLayer, offerImagery, nearestLongitude, trackIndex, referenceMarker */

// Keep points in the same Leaflet world copy when a track crosses the date line.
function nearestLongitude(longitude, reference) {
  return longitude + 360 * Math.round((reference - longitude) / 360);
}

// Fractional sample index in projected space, independent of the display zoom.
function trackIndex(map, points) {
  const path = points.map((p) => map.project(p, 18));
  return (latlng) => {
    const pointer = map.project(latlng, 18);
    let best = Infinity,
      index = 0;
    for (let i = 1; i < path.length; i++) {
      const a = path[i - 1],
        b = path[i];
      const p = L.LineUtil.closestPointOnSegment(pointer, a, b);
      const distance = p.distanceTo(pointer);
      if (distance < best) {
        best = distance;
        index = i - 1 + a.distanceTo(p) / (a.distanceTo(b) || 1);
      }
    }
    return index;
  };
}

function referenceMarker(point) {
  return L.circleMarker(point, {
    radius: 5,
    color: "#263d37",
    weight: 2,
    fillColor: "white",
    fillOpacity: 1,
  });
}

function streetLayer(maxZoom = 22) {
  return L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxNativeZoom: 19,
    maxZoom,
    attribution:
      '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
  });
}

const aerialCoverage = [
  {
    wms: "https://isk.geobasis-bb.de/mapproxy/dop20c/service/wms",
    layer: "bebb_dop20c",
    bounds: [
      [51.3063, 11.2291],
      [53.5727, 14.7702],
    ],
    attribution:
      "© GeoBasis-DE/LGB · © Geoportal Berlin · dl-de/by-2-0 (https://www.govdata.de/dl-de/by-2-0)",
  },
];

function offerImagery(map, layers, streets, { event, status }) {
  const world = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
      maxNativeZoom: 19,
      maxZoom: 22,
      referrerPolicy: "strict-origin",
      attribution:
        '<a href="https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9">Esri</a>, Vantor, Earthstar Geographics and the GIS User Community',
    },
  );
  layers.addBaseLayer(world, "Esri World Imagery");
  const preferred = event?.scouting?.aerial ?? event?.aerial;
  let active = null,
    layer;
  function refresh() {
    const source = (preferred ? [preferred] : aerialCoverage).find(
      (entry) => !entry.bounds || map.getBounds().intersects(entry.bounds),
    );
    if (source === active) return;
    if (layer) {
      if (map.hasLayer(layer)) {
        layer.remove();
        streets.addTo(map);
        status.textContent = "";
      }
      layers.removeLayer(layer);
    }
    active = source;
    layer = source && aerialLayer({ aerial: source }, status);
    if (layer) layers.addBaseLayer(layer, "Aerial imagery");
  }
  map.on("moveend", refresh).whenReady(refresh);
}

function aerialLayer({ aerial: source }, status) {
  if (
    !source?.layer ||
    !source.attribution ||
    !URL.canParse(source.wms) ||
    new URL(source.wms).protocol !== "https:"
  )
    return null;
  const credit = document.createElement("span");
  credit.textContent = source.attribution;
  return L.tileLayer
    .wms(source.wms, {
      layers: source.layer,
      format: "image/jpeg",
      maxNativeZoom: 19,
      maxZoom: 22,
      bounds: source.bounds,
      attribution: credit.innerHTML,
    })
    .on("tileerror", () => {
      status.textContent = "Aerial tile unavailable.";
    });
}
