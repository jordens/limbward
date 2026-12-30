/* global trackProject, projectChanged */
import {
  allowStationDrag,
  startStationView,
  currentView,
  drawStations,
  download,
  highlightStation,
  showStationPosition,
} from "./station-map.js";
import {
  editablePlan,
  editedAperture,
  projectState,
  withStation,
  withoutStation,
} from "./station-plan.js";
import { postPlan, updateReport } from "./station-report.js";

const form = document.querySelector("#station-edit");
const { latitude, longitude, height } = form.elements;
const status = document.querySelector("#edit-status");
const add = document.querySelector("#add-station");
const fieldSheet = document.querySelector("#field-sheet");
const lookup = document.querySelector("#lookup-height");
let selected, draft;
trackProject(() => projectState(currentView.event));

function warnAboutDraft(event) {
  event.preventDefault();
}

function controls(message = "") {
  const locked = Boolean(message || draft);
  document.querySelector(".progress").textContent = message;
  form.inert = Boolean(message);
  currentView.report.inert = locked;
  allowStationDrag(!locked);
  add.disabled = locked || !currentView.next_station;
  for (const id of ["sites-table", "plan-exports", "project-actions"])
    document.getElementById(id).inert = locked;
  fieldSheet.hidden = lookup.hidden = Boolean(draft);
  for (const button of form.querySelectorAll("[type=submit], [type=reset]"))
    button.hidden = !draft;
}

async function submitPlan(plan, query = "") {
  const name = plan.active_station;
  status.textContent = "";
  highlightStation(name);
  if (query === "?height")
    controls(`Looking up ground height at station ${name}…`);
  else if (query === "?station")
    controls(`Tracing the star’s path at station ${name}…`);
  else controls(`Recalculating contact times for station ${name}…`);
  try {
    await updateReport(plan, query);
    if (!plan.prediction) projectChanged();
  } catch (error) {
    highlightStation(draft?.name);
    status.textContent =
      "Could not update prediction. " +
      error.message +
      (draft ? " Apply to retry or cancel the edit." : "");
  } finally {
    controls();
  }
}

function displayStation(site) {
  const saved = currentView.event.stations.find((s) => s.name === site.name);
  selected = saved ?? site;
  draft = saved ? null : site;
  window.removeEventListener("beforeunload", warnAboutDraft);
  status.textContent = "";
  height.required = Boolean(saved);
  document.querySelector("#map").classList.toggle("placing", !saved);
  document.querySelector("#placement-hint").hidden = Boolean(saved);
  document.querySelector("#station-links").hidden = !saved;
  fieldSheet.textContent = "Download field sheet for station " + site.name;
  for (const input of [latitude, longitude, height]) {
    const value = site[input.name]?.toFixed(input === height ? 2 : 5) ?? "";
    input.defaultValue = input.value = value;
  }
}

add.onclick = () => {
  displayStation({ name: currentView.next_station });
  document.querySelector("#station-heading").textContent =
    "New station " + selected.name;
  document.querySelector("#sightline").hidden = true;
  highlightStation(selected.name);
  controls();
  if (!matchMedia("(pointer: coarse)").matches)
    latitude.focus({ preventScroll: true });
  form.scrollIntoView({ block: "nearest" });
};

function value(input) {
  // Preserve the full precision behind an unchanged, rounded display.
  if (!input.value) return undefined;
  return input.defaultValue &&
    input.valueAsNumber === Number(input.defaultValue)
    ? selected[input.name]
    : input.valueAsNumber;
}

function preview(pan = false) {
  draft = editedAperture(
    selected,
    value(latitude),
    value(longitude),
    value(height),
  );
  status.textContent = "";
  if (!draft) drawStations();
  else {
    window.addEventListener("beforeunload", warnAboutDraft);
    if (form.matches(":valid")) showStationPosition(draft, pan);
  }
  controls();
}

function position({ lat, lng }) {
  latitude.value = lat;
  longitude.value = lng;
  preview(true);
}

form.oninput = () => preview();
form.onreset = (event) => {
  event.preventDefault();
  drawStations();
  controls();
};
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && draft && !form.inert) form.reset();
});
form.onsubmit = (event) => {
  event.preventDefault();
  if (draft) submitPlan(withStation(currentView.event, draft));
};
lookup.onclick = () => submitPlan(editablePlan(currentView.event), "?height");
fieldSheet.onclick = async () => {
  controls("Building the field sheet for station " + selected.name + "…");
  try {
    const response = await postPlan("?field", currentView.event);
    download(await response.blob(), "field-sheet.html", selected);
    status.textContent = response.headers.get("X-Limbward-Offline-Roads")
      ? "Field sheet download started without offline roads."
      : "Field sheet download started.";
  } catch (error) {
    status.textContent = "Could not export. " + error.message;
  } finally {
    controls();
  }
};

document.addEventListener("formdata", (event) => {
  if (event.target.matches("#rescout"))
    event.formData.set("plan", JSON.stringify(editablePlan(currentView.event)));
  if (event.target.matches("#update-star"))
    event.formData.set("plan", JSON.stringify(currentView.event));
});

controls();
startStationView({
  displayStation,
  select(site) {
    return submitPlan(
      { ...currentView.event, active_station: site.name },
      "?station",
    );
  },
  move(site, point) {
    displayStation(site);
    position(point);
    form.requestSubmit();
  },
  placeOnMap(point) {
    if (selected.latitude == null && !form.inert) position(point);
  },
  remove(name) {
    if (window.confirm("Remove station " + name + " from this project?"))
      submitPlan(withoutStation(currentView.event, name));
  },
});
