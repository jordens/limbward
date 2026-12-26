/* global fetchWithProgress, highlightTerrainContact */

import { initial, showPrediction } from "./station-map.js";
import { editablePlan } from "./station-plan.js";

export async function postPlan(query, plan) {
  // The terrain panel has its own progress indicator.
  const request = query === "?terrain-map" ? fetch : fetchWithProgress;
  const response = await request(location.pathname + query, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(plan),
  });
  if (!response.ok) throw new Error(await response.text());
  return response;
}

const note = document.querySelector("header p");
const credit = document.querySelector("#prediction-credit");
const navigation = document.querySelector("#sections");
export let currentView = {
  ...initial,
  note: note.textContent,
  credit: credit.textContent,
  navigation: navigation.innerHTML,
  report: document.querySelector("#report"),
};
const views = new Map([[initial.active, currentView]]);

export async function updateReport(plan, query) {
  const name = plan.active_station;
  let view = query === "?station" && views.get(name);
  if (!view) {
    const response = await postPlan(query, plan);
    const { figure, ...result } = await response.json();
    const report = document.createElement("main");
    report.id = "report";
    report.innerHTML = figure;
    view = { ...result, report };
    // Only successful edits invalidate the array's other reports.
    if (!plan.prediction) views.clear();
  }
  views.delete(view.active);
  views.set(view.active, view);
  if (views.size > 8) views.delete(views.keys().next().value);

  currentView.report.replaceWith(view.report);
  currentView = view;
  note.textContent = view.note;
  credit.textContent = view.credit;
  navigation.innerHTML = view.navigation;
  showPrediction(view);
  observeTerrain(view);
}

// The button, its pending request and its result belong to the same cached panel.
const observer = new IntersectionObserver((entries) => {
  for (const { target, isIntersecting } of entries)
    if (isIntersecting && target.isConnected) target.click();
});

function observeTerrain({ report, event }) {
  observer.disconnect();
  const button = report.querySelector("#load-terrain");
  if (!button || button.disabled) return;
  button.onclick = async () => {
    observer.unobserve(button);
    button.disabled = true;
    const status = button.nextElementSibling;
    status.textContent = "Drawing lunar terrain…";
    try {
      const response = await postPlan("?terrain-map", editablePlan(event));
      button.outerHTML = await response.text();
      status.remove();
      highlightTerrainContact(report);
    } catch (error) {
      status.textContent = "Could not draw lunar terrain. " + error.message;
      button.disabled = false;
    }
  };
  observer.observe(button);
}

observeTerrain(currentView);
