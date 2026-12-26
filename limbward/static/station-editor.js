/* global trackProject, projectChanged, highlightTerrainContact */

import {
  initial,
  allowStationDrag,
  startStationView,
  showPrediction,
  download,
  highlightStation,
  showStationPosition,
} from "./station-map.js";

import {
  editablePlan,
  editedAperture,
  placeStation,
  projectState,
  withStation,
  withoutStation,
} from "./station-plan.js";

const editor = document.querySelector("#sites-table");
const editStatus = document.querySelector("#edit-status");
const addStation = document.querySelector("#add-station");
const report = document.querySelector("#report");
const navigation = document.querySelector("#sections");
const title = document.querySelector("header h1");
const note = document.querySelector("header p");
let currentView = {
  ...initial,
  title: title.textContent,
  note: note.textContent,
  navigation: navigation.innerHTML,
  figure: report.innerHTML,
};

const views = new Map([[initial.active, currentView]]);
trackProject(() => projectState(currentView.event));
let placing = false;
let draft = null;
const terrainObserver = new IntersectionObserver((entries) => {
  for (const entry of entries)
    if (entry.isIntersecting && entry.target.isConnected)
      loadTerrain(entry.target);
});
function observeTerrain() {
  terrainObserver.disconnect();
  const button = document.querySelector("#load-terrain");
  if (button) {
    button.onclick = () => loadTerrain(button);
    terrainObserver.observe(button);
  }
}
async function fetchTerrain() {
  const response = await fetch(location.pathname + "?terrain-map", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(editablePlan(currentView.event)),
  });
  if (!response.ok) throw new Error(await response.text());
  return response.text();
}
async function loadTerrain(button) {
  if (button.disabled) return;
  terrainObserver.unobserve(button);
  button.disabled = true;
  const status = button.nextElementSibling;
  const view = currentView;
  status.textContent = "Drawing lunar terrain…";
  try {
    view.terrain ??= fetchTerrain();
    const figure = await view.terrain;
    if (!button.isConnected) return;
    status.remove();
    button.outerHTML = figure;
    highlightTerrainContact();
  } catch (error) {
    delete view.terrain;
    status.textContent = "Could not draw lunar terrain. " + error.message;
    button.disabled = false;
  }
}
function warnAboutDraft(event) {
  event.preventDefault();
}
function setPlacement(enabled) {
  placing = enabled;
  addStation.setAttribute("aria-pressed", String(enabled));
  document.getElementById("map").classList.toggle("placing", enabled);
  document.getElementById("placement-hint").textContent = enabled
    ? "Click map to place station."
    : "";
}
async function requestPrediction(next, query) {
  const name = next.active_station;
  const send = () =>
    fetch(location.pathname + query, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(next),
    });
  let response = await send();
  const placed = next.stations?.find(
    (site) => site.name === name && site.height == null,
  );
  if (response.status === 422 && placed) {
    const input = window.prompt(
      "Terrain height unavailable. Enter the aperture height in metres above the WGS84 ellipsoid for station " +
        name +
        ".",
    );
    if (input?.trim() && Number.isFinite(Number(input))) {
      Object.assign(placed, {
        height: Number(input),
        height_source: "manual",
      });
      if (placed === draft) {
        form.elements.height.value = placed.height;
        showStationPosition(placed);
      }
      response = await send();
    }
  }
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

function selectStation(site) {
  if (placing) setPlacement(false);
  const cached = views.get(site.name);
  if (cached) {
    editStatus.textContent = "";
    displayView(cached);
    return;
  }
  return submitPlan(
    { ...currentView.event, active_station: site.name },
    "?station",
  );
}

async function submitPlan(next, query = "") {
  if (form.inert) return;
  editStatus.textContent = "";
  const name = next.active_station;
  setBusy(name ? `Calculating station ${name}…` : "Calculating array…");
  highlightStation(name);
  report.setAttribute("aria-busy", "true");
  for (const button of report.querySelectorAll(".contact-time"))
    button.disabled = true;
  try {
    const result = await requestPrediction(next, query);
    const edited = !next.prediction;
    if (edited) views.clear();
    displayView(result);
    if (edited) projectChanged();
    editStatus.textContent = "";
  } catch (error) {
    highlightStation(draft?.name);
    for (const button of report.querySelectorAll(".contact-time"))
      button.disabled = false;
    editStatus.textContent =
      "Could not update prediction. " +
      error.message +
      (draft ? " Apply to retry or cancel the edit." : "");
  } finally {
    report.removeAttribute("aria-busy");
    setBusy();
  }
}
function displayView(result) {
  currentView = result;
  views.delete(result.active);
  views.set(result.active, result);
  if (views.size > 8) views.delete(views.keys().next().value);
  title.textContent = result.title;
  document.title = result.title + " · Limbward";
  note.textContent = result.note;
  navigation.innerHTML = result.navigation;
  report.innerHTML = result.figure;
  showPrediction(result);
  observeTerrain();
}
function setBusy(message = "") {
  if (message && placing) setPlacement(false);
  const pendingMove = draft !== null;
  allowStationDrag(!message && !pendingMove);
  addStation.disabled =
    Boolean(message) || pendingMove || currentView.stations.length >= 64;
  document.querySelector(".progress").textContent = message;
  form.inert = Boolean(message);
  for (const id of ["sites-table", "plan-exports", "project-actions"])
    document.getElementById(id).inert = Boolean(message) || pendingMove;
  for (const button of form.querySelectorAll(
    "button[type=submit],button[type=reset]",
  ))
    button.hidden = !pendingMove;
  fieldSheet.disabled = lookup.disabled = pendingMove;
}
async function downloadFieldSheet(site) {
  setBusy("Preparing field sheet for station " + site.name + "…");
  try {
    const response = await fetch(location.pathname + "?field", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...currentView.event, active_station: site.name }),
    });
    if (!response.ok) throw new Error(await response.text());
    download(await response.blob(), "field-sheet.html", site);
    editStatus.textContent = response.headers.get("X-Limbward-Offline-Roads")
      ? "Field sheet downloaded without offline roads."
      : "Field sheet ready.";
  } catch (error) {
    editStatus.textContent = "Could not export. " + error.message;
  } finally {
    setBusy();
  }
}

document.addEventListener("submit", (event) => {
  if (event.target.matches("#rescout, #update-star"))
    event.target.elements.plan.value = JSON.stringify(
      editablePlan(currentView.event),
    );
  if (event.target.id === "rescout")
    document.querySelector(".progress").textContent =
      "Calculating the scouting track…";
});
window.addEventListener("pageshow", (event) => {
  if (event.persisted) document.querySelector(".progress").textContent = "";
});
addStation.onclick = () => setPlacement(!placing);
document.addEventListener("keydown", (event) => {
  if (placing && event.key === "Escape") setPlacement(false);
});

function placeOnMap(point) {
  if (!placing || editor.inert) return;
  setPlacement(false);
  submitPlan(placeStation(currentView.event, point));
}

function removeStation(name) {
  if (window.confirm("Remove station " + name + " from this project?"))
    submitPlan(withoutStation(currentView.event, name));
}

const form = document.querySelector("#station-edit");
const fields = [...form.querySelectorAll("input")];
const fieldSheet = document.querySelector("#field-sheet");
const lookup = document.querySelector("#lookup-height");
let selectedSite;
function displayStation(site) {
  draft = null;
  window.removeEventListener("beforeunload", warnAboutDraft);
  selectedSite = currentView.event.stations.find((s) => s.name === site.name);
  for (const input of fields) {
    const value =
      site[input.name]?.toFixed(input.name === "height" ? 2 : 5) ?? "";
    input.defaultValue = input.value = value;
  }
  fieldSheet.textContent = "Download field sheet for station " + site.name;
}
function draftValue(input) {
  // An untouched coordinate keeps its full precision behind the rounded display.
  return input.defaultValue !== "" &&
    input.valueAsNumber === Number(input.defaultValue)
    ? selectedSite[input.name]
    : input.valueAsNumber;
}
function previewDraft(latitude, longitude, height, pan = false) {
  draft = editedAperture(selectedSite, latitude, longitude, height);
  if (!draft) {
    if (selectedSite.name !== currentView.active) showPrediction(currentView);
    else {
      window.removeEventListener("beforeunload", warnAboutDraft);
      showStationPosition(
        currentView.stations.find((s) => s.name === selectedSite.name),
      );
    }
    editStatus.textContent = "";
  } else {
    if (placing) setPlacement(false);
    window.addEventListener("beforeunload", warnAboutDraft);
    if (fields.every((input) => input.validity.valid))
      showStationPosition(draft, pan);
    editStatus.textContent =
      "Station inputs edited. Results show the last calculation.";
  }
  setBusy();
}

function applyDraft() {
  if (!draft) return;
  return submitPlan(withStation(currentView.event, draft));
}

function moveStation(site, point) {
  displayStation(site);
  form.elements.latitude.value = point.lat;
  form.elements.longitude.value = point.lng;
  previewDraft(point.lat, point.lng, site.height, true);
  return applyDraft();
}

form.oninput = () => {
  const { latitude, longitude, height } = form.elements;
  previewDraft(draftValue(latitude), draftValue(longitude), draftValue(height));
};
form.onreset = (event) => {
  event.preventDefault();
  showPrediction(currentView);
  editStatus.textContent = "";
  setBusy();
};
form.onsubmit = (event) => {
  event.preventDefault();
  applyDraft();
};
lookup.onclick = () => submitPlan(editablePlan(currentView.event), "?height");
fieldSheet.onclick = () => downloadFieldSheet(selectedSite);

observeTerrain();
startStationView({
  select: selectStation,
  move: moveStation,
  placeOnMap,
  displayStation,
  remove: removeStation,
});
setBusy();
