/* global L, addStationLayers, nearestLongitude, trackIndex, referenceMarker, fileSlug, downloadFile, stationKml, saveProject, downloadProject */

let currentView = JSON.parse(document.getElementById("map-data").textContent);
const {
  roads,
  editable,
  road_extent: box,
  road_error,
  epoch: initialEpoch,
} = currentView;
const fixedStation = !editable && currentView.active != null;
const map = L.map("map", { maxZoom: 22 });
const origin =
  currentView.event?.reference.longitude ?? currentView.stations[0].longitude;
function localPoint([lat, lon]) {
  return [lat, nearestLongitude(lon, origin)];
}
function stationPoint(site) {
  return localPoint([site.latitude, site.longitude]);
}
function fitStations() {
  map.fitBounds(currentView.stations.map(stationPoint), {
    padding: [35, 25],
    maxZoom: 17,
  });
}
fitStations();
const tools = L.control({ position: "topleft" });
tools.onAdd = () => {
  const panel = document.getElementById("station-map-tools");
  L.DomEvent.disableClickPropagation(panel);
  panel.hidden = false;
  panel.querySelector("#array-view").onclick = fitStations;
  return panel;
};
tools.addTo(map);
L.control.scale({ imperial: false }).addTo(map);
addStationLayers(map, currentView);

const stationPins = new Map();
const placementAxis = L.layerGroup().addTo(map);
function drawPlacementAxis() {
  const { transect, guide } = currentView;
  placementAxis.clearLayers();
  document.querySelector("#station-line-key").hidden = !guide;
  const key = document.getElementById("scan-key");
  key.hidden = !guide?.scan;
  const style = { color: "#476760", weight: 2, interactive: false };
  if (!guide) {
    if (transect)
      L.polyline(transect.map(stationPoint), style).addTo(placementAxis);
    return;
  }
  const { offsets, band, scan } = guide;
  const points = guide.points.map(localPoint);
  L.polyline(points, style).addTo(placementAxis);
  if (guide.origin)
    referenceMarker(localPoint(guide.origin))
      .addTo(placementAxis)
      .bindTooltip("Campaign origin · 0 m");
  const zeroIndex = offsets.indexOf(0);
  if (zeroIndex >= 0) {
    L.circleMarker(points[zeroIndex], {
      radius: 3,
      color: "white",
      weight: 1.5,
      fillColor: "#263d37",
      fillOpacity: 1,
      interactive: false,
    })
      .addTo(placementAxis)
      .bindTooltip("0 m", {
        permanent: true,
        direction: "bottom",
        className: "track-time",
      });
  }
  if (band.length) {
    const [a, b] = band.map((m) => offsets.indexOf(m));
    L.polyline(points.slice(a, b + 1), {
      ...style,
      weight: 4,
      opacity: 0.6,
    }).addTo(placementAxis);
  }
  for (const line of guide.station_parallels)
    L.polyline(line.map(localPoint), {
      ...style,
      weight: 1.5,
      dashArray: "6 4",
    }).addTo(placementAxis);
  if (!scan) return;
  const path = scan.points.map(localPoint);
  const nearest = trackIndex(map, path);
  L.polyline(path, {
    interactive: false,
    smoothFactor: 0,
    opacity: 1,
    color: "white",
    weight: 4,
  }).addTo(placementAxis);
  L.polyline(path, {
    color: "#802568",
    className: "limb-scan",
    smoothFactor: 0,
    weight: 2.4,
    opacity: 1,
  })
    .addTo(placementAxis)
    .bindTooltip("", { sticky: true })
    .on("mousemove", ({ target, latlng }) => {
      const index = nearest(latlng);
      const i = Math.floor(index);
      const start = scan.points[i][2],
        end = scan.points[i + 1]?.[2] ?? start;
      const seconds = start + (end - start) * (index - i);
      const utc = new Date(
        Date.parse(scan.epoch) + Math.round(seconds * 10) * 100,
      );
      target.setTooltipContent(
        `Scan here · ${utc.toISOString().slice(0, 21).replace("T", " ")} UTC`,
      );
    });
  const direction = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][
    Math.round(scan.dark_bearing / 45) % 8
  ];
  key.textContent = `Plum line · lunar limb scan at ${scan.height_m.toFixed(2)} m WGS84 · occulted toward ${direction}. Use the timeline for station contacts.`;
}

const sightLayer = L.layerGroup().addTo(map);
const corridorLayer = L.layerGroup().addTo(map);
const tickLayer = L.layerGroup().addTo(map);
function timeMark({ point, time }, epoch) {
  const seconds = (time - epoch) / 1000;
  const magnitude = Math.abs(seconds);
  const number =
    magnitude < 1 ? Number(magnitude.toPrecision(1)) : Math.round(magnitude);
  const sign = seconds < 0 ? "−" : seconds > 0 ? "+" : "";
  L.circleMarker(map.containerPointToLatLng(point), {
    radius: 2,
    color: "#305f78",
    interactive: false,
  })
    .addTo(tickLayer)
    .bindTooltip(`${sign}${number} s`, {
      permanent: true,
      direction: "top",
      className: "track-time",
    });
}

function visibleSegments(nodes) {
  const inset = L.point(38, 28);
  const bounds = L.bounds(inset, map.getSize().subtract(inset));
  const track = nodes.map((n) => ({
    point: map.latLngToContainerPoint(localPoint(n.centre)),
    time: Date.parse(n.epoch),
  }));
  const segments = [];
  for (let i = 1; i < track.length; i++) {
    const a = track[i - 1],
      b = track[i];
    const length = a.point.distanceTo(b.point);
    if (!length) continue;
    const clipped = L.LineUtil.clipSegment(a.point, b.point, bounds);
    if (!clipped) continue;
    segments.push(
      clipped.map((point) => ({
        point,
        time: a.time + ((b.time - a.time) * a.point.distanceTo(point)) / length,
      })),
    );
  }
  return segments;
}

function drawTimes() {
  tickLayer.clearLayers();
  const segments = visibleSegments(currentView.corridor?.nodes ?? []);
  if (!segments.length) return;
  const epoch = Date.parse(currentView.event?.timeline_epoch ?? initialEpoch);
  const first = segments[0][0],
    last = segments.at(-1)[1];
  const crossing = segments.find(
    ([a, b]) => a.time <= epoch && epoch <= b.time && a.time < b.time,
  );
  if (crossing) {
    const [a, b] = crossing;
    const fraction = (epoch - a.time) / (b.time - a.time);
    const zero = a.point.add(b.point.subtract(a.point).multiplyBy(fraction));
    timeMark({ point: zero, time: epoch }, epoch);
    const far =
      zero.distanceTo(first.point) >= zero.distanceTo(last.point)
        ? first
        : last;
    if (zero.distanceTo(far.point) >= 140 && Math.abs(far.time - epoch) >= 1000)
      timeMark(far, epoch);
  } else if (
    last.time - first.time >= 30000 &&
    first.point.distanceTo(last.point) >= 200
  ) {
    // Two separated clocks show direction and pace at regional scale.
    timeMark(first, epoch);
    timeMark(last, epoch);
  } else {
    const duration = ([a, b]) => b.time - a.time;
    const [a, b] = segments.reduce((x, y) =>
      duration(x) >= duration(y) ? x : y,
    );
    timeMark(
      { point: a.point.add(b.point).divideBy(2), time: (a.time + b.time) / 2 },
      epoch,
    );
  }
}
function drawCorridor() {
  const { nodes, reason, minimum_crossings } = currentView.corridor ?? {};
  corridorLayer.clearLayers();
  document.querySelector("#track-key").hidden = !nodes?.length;
  document.querySelector("#corridor-status").textContent = reason
    ? "Regional graze limit unavailable. " + reason
    : "";
  if (nodes?.length) {
    const outline = [
      ...nodes.map((n) => localPoint(n.low)),
      ...nodes.map((n) => localPoint(n.high)).reverse(),
    ];
    for (const [color, weight] of [
      ["#fff", 4],
      ["#24566b", 2],
    ])
      L.polygon(outline, {
        color,
        weight,
        opacity: 1,
        fill: false,
        interactive: false,
      }).addTo(corridorLayer);
    L.polyline(
      nodes.map((n) => localPoint(n.centre)),
      { color: "#154e85", weight: 3, dashArray: "14 5 2 5" },
    )
      .addTo(corridorLayer)
      .bindTooltip("Smooth-Moon graze limit");
    document.querySelector("#track-key span").textContent =
      `The solid outline encloses the estimated band with at least ${minimum_crossings} contacts from sampled cross-track cuts.`;
  }
  drawTimes();
}
map.on("moveend", drawTimes);

function download(blob, suffix, site) {
  const { stations, event: eventPlan } = currentView;
  const date = eventPlan.epoch.slice(0, 10);
  const target = fileSlug(eventPlan.title.split(" · ")[0]) || "graze";
  const centre = site
    ? L.latLng(stationPoint(site)).wrap()
    : L.latLngBounds(stations.map(stationPoint)).getCenter().wrap();
  const latitude =
    Math.abs(centre.lat).toFixed(3) + (centre.lat < 0 ? "S" : "N");
  const longitude =
    Math.abs(centre.lng).toFixed(3) + (centre.lng < 0 ? "W" : "E");
  const station = site
    ? "station-" + (fileSlug(site.name) || stations.indexOf(site) + 1) + "_"
    : "";
  downloadFile(
    blob,
    `${date}_${target}_${station}${latitude}-${longitude}_${suffix}`,
  );
}
if (currentView.event) {
  document.querySelector("#save-kml").onclick = () =>
    download(stationKml(currentView), "station-map.kml");
  if (editable) {
    for (const control of document.querySelectorAll("#project-actions button"))
      control.onclick = () =>
        saveProject(currentView.event, control.value === "save-as");
  } else
    document.querySelector("#save-plan").onclick = () =>
      downloadProject(currentView.event);
}

const coordinates = document.getElementById("coordinates");
async function selectStation(site) {
  if (coordinates.closest("table").inert) return;
  map.panInside(stationPoint(site), { padding: [20, 20], animate: false });
  if (site.name !== currentView.active) {
    if (editing) await editing.select(site);
    else {
      currentView.active = site.name;
      drawStations();
    }
  }
}

function showStationSightline(station) {
  const { name, latitude, longitude, sightline: sight } = station;
  document.querySelector("#station-heading").textContent = "Station " + name;
  const link = document.querySelector("#station-link");
  const links = document.querySelector("#site-views");
  const osm = document.querySelector("#osm-link");
  links.replaceChildren(link, " · ", osm);
  link.textContent = `Directions to ${name} in Google Maps`;
  link.href = `https://www.google.com/maps/dir/?api=1&destination=${latitude}%2C${longitude}`;
  osm.href = `https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=18/${latitude}/${longitude}`;
  sightLayer.clearLayers();
  const note = document.querySelector("#sightline");
  note.hidden = !sight;
  if (!sight) return;
  L.polyline([stationPoint(station), localPoint(sight.end)], {
    color: "#3d6070",
    weight: 3,
    dashArray: "6 4",
    interactive: false,
  }).addTo(sightLayer);
  const surface = sight.surface;
  const obstruction = surface?.margin < 0 && surface.point;
  if (obstruction) {
    L.circleMarker(localPoint(surface.point), {
      radius: 5,
      color: "#fff",
      weight: 2,
      fillColor: "#a33b13",
      fillOpacity: 1,
    })
      .addTo(sightLayer)
      .bindTooltip("Mapped obstruction");
  }
  note.textContent = surface
    ? `Dashed sightline from the station · ${obstruction ? "red dot at mapped obstruction" : "mapped surface"} ${Math.abs(surface.margin).toFixed(1)}° ${surface.margin < 0 ? "above" : "below"} target at ${surface.distance} m.`
    : "Dashed sightline from the station toward the star.";
  const location = { lat: station.latitude, lng: station.longitude };
  const azimuth = sight.azimuth[1].toFixed(2),
    altitude = sight.altitude[1].toFixed(2);
  const epoch = currentView.event?.timeline_epoch;
  if (epoch && station.window) {
    const middle = (station.window[0] + station.window[1]) / 2;
    const second = Math.round(Date.parse(epoch) / 1000 + middle);
    if (Number.isFinite(second))
      location.date = new Date(second * 1000)
        .toISOString()
        .replace(".000Z", "Z");
  }
  function addView(label, base, parameters) {
    const link = document.createElement("a");
    link.href = base + new URLSearchParams({ ...location, ...parameters });
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = label;
    links.append(" · ", link);
  }
  if (Math.abs(station.latitude) <= 85) {
    addView("Terrain horizon in PeakFinder", "https://www.peakfinder.com/?", {
      name: "Station " + station.name,
      azi: azimuth,
      alt: Math.max(-25, Math.min(25, Math.round(sight.altitude[1]))),
      fov: "62",
      cfg: "esmr",
      teleazi: azimuth,
      telealt: altitude,
      ...(Number.isFinite(station.height_above_ground_m)
        ? { off: Math.round(station.height_above_ground_m) }
        : {}),
    });
  }
  if (location.date) {
    addView("Finder field in Stellarium", "https://stellarium-web.org/?", {
      az: azimuth,
      alt: altitude,
      fov: "4",
      elev: station.height,
    });
  }
}

let editing;
function showRoadCoverage() {
  const coverage = document.querySelector("#road-coverage");
  const bounds =
    box && L.latLngBounds([box.ymin, box.xmin], [box.ymax, box.xmax]);
  const outside = currentView.stations.filter(
    (s) => bounds && !bounds.contains([s.latitude, s.longitude]),
  );
  coverage.textContent = outside.length
    ? "Outside the road extract extent: " +
      outside.map((s) => s.name).join(", ") +
      "."
    : road_error ||
      (!roads && editable
        ? "Downloading a field sheet also fetches roads for offline use."
        : "");
}

function drawStationPin(site) {
  const code = currentView.labels[site.name] ?? site.name;
  const existing = stationPins.get(site.name);
  if (existing) {
    existing.setLatLng(stationPoint(site));
    existing.getElement().querySelector("b").textContent = code;
    return;
  }
  const label = document.createElement("b");
  label.textContent = code;
  const icon = L.divIcon({
    className: "station-pin",
    html: label,
    iconSize: [32, 32],
  });
  const pin = L.marker(stationPoint(site), {
    icon,
    draggable: editable,
    title: site.name,
    autoPanOnFocus: false,
  }).addTo(map);
  stationPins.set(site.name, pin);
  const currentSite = () =>
    currentView.stations.find((station) => station.name === site.name);
  if (fixedStation) {
    const popup = document.createElement("div");
    const heading = document.createElement("strong");
    heading.textContent = "Station " + site.name;
    popup.append(heading);
    for (const detail of [
      site.latitude.toFixed(5) + "°, " + site.longitude.toFixed(5) + "°",
      site.window_label && "Prediction window " + site.window_label,
    ].filter(Boolean))
      popup.append(document.createElement("br"), detail);
    pin.bindPopup(popup);
  } else pin.on("click", () => selectStation(currentSite()));

  if (editing)
    pin.on("dragend", () =>
      editing.move(currentSite(), pin.getLatLng().wrap()),
    );
}

function drawStationRow(site, named) {
  const { labels, active, stations } = currentView;
  const row = coordinates.insertRow();
  row.dataset.station = site.name;
  const nameCell = row.insertCell();
  if (fixedStation) {
    nameCell.textContent = labels[site.name];
  } else {
    const link = document.createElement("a");
    link.href = "#site=" + encodeURIComponent(site.name);
    link.textContent = labels[site.name];
    nameCell.append(link);
    row.onclick = async (e) => {
      if (
        e.target.closest("button") ||
        e.ctrlKey ||
        e.metaKey ||
        e.shiftKey ||
        e.altKey ||
        (!e.target.closest("a") && !window.getSelection().isCollapsed)
      )
        return;
      e.preventDefault();
      await selectStation(site);
      coordinates
        .querySelector("tr[aria-current] a")
        ?.focus({ preventScroll: true });
    };
  }

  if (named)
    row.insertCell().textContent =
      labels[site.name] === site.name ? "—" : site.name;
  updateApertureRow(row, site);
  if (editing) {
    const cell = row.insertCell();
    cell.className = "screen-only";
    if (site.name === active && stations.length > 1) {
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "Remove";
      remove.setAttribute("aria-label", "Remove station " + site.name);
      remove.onclick = () => editing.remove(site.name);
      cell.append(remove);
    }
  }
}

function updateApertureRow(row, site) {
  const surface = site.mapped_surface;
  const values = {
    offset: site.offset?.toFixed(0),
    latitude: site.latitude.toFixed(5),
    longitude: site.longitude.toFixed(5),
    surface:
      surface &&
      [surface.height.toFixed(1), surface.dataset].filter(Boolean).join(" · "),
    height: site.height?.toFixed(2),
  };
  for (const [key, value] of Object.entries(values)) {
    const cell =
      row.querySelector(`[data-coordinate="${key}"]`) ?? row.insertCell();
    cell.dataset.coordinate = key;
    cell.textContent = value ?? "—";
  }
}

function highlightStation(name = currentView.active) {
  for (const group of document.querySelectorAll(
    "#coordinates tr, #contacts tbody",
  )) {
    if (group.dataset.station === name)
      group.setAttribute("aria-current", "true");
    else group.removeAttribute("aria-current");
  }
  for (const [station, pin] of stationPins) {
    pin.setZIndexOffset(station === name ? 1000 : 0);
    pin.getElement().classList.toggle("active", station === name);
  }
}

function showStationPosition(site, pan = false) {
  const point = stationPoint(site);
  drawStationPin(site);
  if (pan) map.panInside(point, { padding: [20, 20], animate: false });
  const row = [...coordinates.rows].find(
    (row) => row.dataset.station === site.name,
  );
  if (row) {
    showStationSightline(site);
    updateApertureRow(row, site);
  } else sightLayer.clearLayers();
  highlightStation(site.name);
}

function drawStations() {
  const { stations, active, labels } = currentView;
  for (const [name, pin] of stationPins) {
    if (stations.some((site) => site.name === name)) continue;
    pin.remove();
    stationPins.delete(name);
  }

  showRoadCoverage();
  const selected =
    stations.find((s) => s.name === active) ||
    stations[Math.floor(stations.length / 2)];
  showStationSightline(selected);
  editing?.displayStation(selected);
  coordinates.replaceChildren();
  const named = stations.some((site) => labels[site.name] !== site.name);
  document.querySelector("#station-name-column").hidden = !named;
  for (const site of stations) {
    drawStationPin(site);
    drawStationRow(site, named);
  }
  highlightStation();
}

function allowStationDrag(allowed) {
  for (const pin of stationPins.values()) {
    if (allowed) pin.dragging.enable();
    else pin.dragging.disable();
  }
}

function showPrediction(result) {
  currentView = result;
  drawStations();
  drawPlacementAxis();
  drawCorridor();
}

function focusSite() {
  const request = new URLSearchParams(location.hash.slice(1)).get("site");
  if (!request) return;
  const site = currentView.stations.find(
    (point) => point.name === request || "0," + point.name === request,
  );
  if (site) {
    selectStation(site);
    map.setView(stationPoint(site), 19);
    map.getContainer().scrollIntoView({ block: "center" });
  }
}

function startStationView(controls) {
  editing = controls;
  if (editing)
    map.on("click", (event) => editing.placeOnMap(event.latlng.wrap()));
  showPrediction(currentView);
  if (!fixedStation) {
    window.addEventListener("hashchange", focusSite);
    focusSite();
  }
}
if (!editable) startStationView();

export {
  currentView,
  drawStations,
  startStationView,
  showPrediction,
  download,
  highlightStation,
  showStationPosition,
  allowStationDrag,
};
