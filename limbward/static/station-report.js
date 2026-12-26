/* global highlightTerrainContact */

import { initial, showPrediction } from "./station-map.js";
import { editablePlan } from "./station-plan.js";
import { postPlan } from "./station-requests.js";

const report = document.querySelector("#report");
const navigation = document.querySelector("#sections");
const title = document.querySelector("header h1");
const note = document.querySelector("header p");
const credit = document.querySelector("#prediction-credit");
export let currentView = {
  ...initial,
  title: title.textContent,
  note: note.textContent,
  credit: credit.textContent,
  navigation: navigation.innerHTML,
  figure: report.innerHTML,
};

const views = new Map([[initial.active, currentView]]);

export function revisit(name) {
  const view = views.get(name);
  if (!view) return false;
  displayView(view);
  return true;
}

function setReportBusy(busy) {
  if (busy) report.setAttribute("aria-busy", "true");
  else report.removeAttribute("aria-busy");
  for (const button of report.querySelectorAll(".contact-time"))
    button.disabled = busy;
}

export async function updateReport(plan, query, supplyHeight) {
  setReportBusy(true);
  try {
    const edited = !plan.prediction;
    const response = await postPlan(
      query,
      plan,
      edited ? supplyHeight : undefined,
    );
    const result = await response.json();
    // Only a successful recalculation supersedes the other stations' reports.
    if (edited) views.clear();
    displayView(result);
    return edited;
  } finally {
    setReportBusy(false);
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
  credit.textContent = result.credit;
  navigation.innerHTML = result.navigation;
  report.innerHTML = result.figure;
  showPrediction(result);
  observeTerrain(result);
}

let terrainObserver;
function observeTerrain(view) {
  terrainObserver?.disconnect();
  terrainObserver = null;
  const button = report.querySelector("#load-terrain");
  if (!button) return;
  const load = () => {
    if (button.disabled || !button.isConnected) return;
    terrainObserver?.disconnect();
    terrainObserver = null;
    loadTerrain(view, button);
  };
  button.onclick = load;
  if (view.terrain) return load();
  terrainObserver = new IntersectionObserver((entries) => {
    if (entries.some((entry) => entry.isIntersecting)) load();
  });
  terrainObserver.observe(button);
}

async function fetchTerrain(event) {
  const response = await postPlan("?terrain-map", editablePlan(event));
  return response.text();
}

async function loadTerrain(view, button) {
  button.disabled = true;
  const status = button.nextElementSibling;
  status.textContent = "Drawing lunar terrain…";
  try {
    // Revisiting a station creates a new button for the same pending or completed map.
    view.terrain ??= fetchTerrain(view.event);
    const figure = await view.terrain;
    if (!button.isConnected) return;
    status.remove();
    button.outerHTML = figure;
    highlightTerrainContact();
  } catch (error) {
    delete view.terrain;
    if (!button.isConnected) return;
    status.textContent = "Could not draw lunar terrain. " + error.message;
    button.disabled = false;
  }
}

observeTerrain(currentView);
