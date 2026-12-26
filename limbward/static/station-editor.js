/* global trackProject, projectChanged */

import {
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

import { currentView, revisit, updateReport } from "./station-report.js";
import { postPlan } from "./station-requests.js";

const editor = document.querySelector("#sites-table");
const editStatus = document.querySelector("#edit-status");
const addStation = document.querySelector("#add-station");
trackProject(() => projectState(currentView.event));
let placing = false;
let draft = null;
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
function supplyHeight(site) {
  const input = window.prompt(
    "Terrain height unavailable. Enter the aperture height in metres above the WGS84 ellipsoid for station " +
      site.name +
      ".",
  );
  if (!input?.trim() || !Number.isFinite(Number(input))) return false;
  site.height = Number(input);
  site.height_source = "manual";
  if (site === draft) {
    form.elements.height.value = site.height;
    showStationPosition(site);
  }
  return true;
}

function selectStation(site) {
  if (placing) setPlacement(false);
  editStatus.textContent = "";
  if (revisit(site.name)) return;
  return submitPlan(
    { ...currentView.event, active_station: site.name },
    "?station",
  );
}

async function submitPlan(next, query = "") {
  if (form.inert) return;
  editStatus.textContent = "";
  const name = next.active_station;
  if (query === "?height")
    setBusy(`Looking up ground height at station ${name}…`);
  else if (next.prediction)
    setBusy(`Tracing the star’s path at station ${name}…`);
  else setBusy(`Recalculating contact times for station ${name}…`);
  highlightStation(name);
  try {
    const edited = await updateReport(next, query, supplyHeight);
    if (edited) projectChanged();
    editStatus.textContent = "";
  } catch (error) {
    highlightStation(draft?.name);
    editStatus.textContent =
      "Could not update prediction. " +
      error.message +
      (draft ? " Apply to retry or cancel the edit." : "");
  } finally {
    setBusy();
  }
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
  setBusy("Building the field sheet for station " + site.name + "…");
  try {
    const response = await postPlan("?field", currentView.event);
    download(await response.blob(), "field-sheet.html", site);
    editStatus.textContent = response.headers.get("X-Limbward-Offline-Roads")
      ? "Field sheet download started without offline roads."
      : "Field sheet download started.";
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
      "Apply to recalculate contacts, or cancel to restore the previous position.";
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

startStationView({
  select: selectStation,
  move: moveStation,
  placeOnMap,
  displayStation,
  remove: removeStation,
});
setBusy();
