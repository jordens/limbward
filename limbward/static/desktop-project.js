/* global downloadProject */
/* exported saveProject, trackProject, projectChanged */

const storageMeta = document.querySelector('meta[name="desktop-project"]');
let projectBinding = storageMeta ? JSON.parse(storageMeta.content) : null;
const saveControl = document.querySelector("#project-actions");
const saveAsControl = document.querySelector("#save-as");
const saveStatus = document.querySelector("#save-status");
let readState;
let savedState;
let unsaved = document.body.hasAttribute("data-edited");
function warnBeforeLeaving(e) {
  e.preventDefault();
  e.returnValue = true;
}
function trackProject(read, initial = read()) {
  readState = read;
  savedState = unsaved ? null : JSON.stringify(initial);
  saveControl.disabled = false;
  if (saveAsControl) saveAsControl.hidden = !projectBinding.key;
  projectChanged();
}
function projectChanged() {
  unsaved = JSON.stringify(readState()) !== savedState;
  if (unsaved) window.addEventListener("beforeunload", warnBeforeLeaving);
  else window.removeEventListener("beforeunload", warnBeforeLeaving);
  const text = projectStatus();
  if (text !== saveStatus.textContent) saveStatus.textContent = text;
}
function projectStatus() {
  if (!unsaved) return storageMeta?.dataset.name || saveStatus.dataset.contents;
  if (!storageMeta) return "Changes only in this tab";
  const { destination } = storageMeta.dataset;
  if (projectBinding.key) return "Changes not saved to " + destination;
  if (storageMeta.hasAttribute("data-native"))
    return "Changes only in this tab · Choose a file when saving";
  return "Changes only in this tab · Save to " + destination;
}
document.addEventListener("formdata", (e) => {
  if (!e.target.elements.plan || e.target.target === "_blank") return;
  if (projectBinding?.key)
    e.formData.set("desktop", JSON.stringify(projectBinding));
  if (unsaved) {
    // The next planner page receives the edited project in this form.
    e.formData.set("edited", "1");
    window.removeEventListener("beforeunload", warnBeforeLeaving);
  }
});
window.addEventListener("pageshow", () => {
  if (unsaved) window.addEventListener("beforeunload", warnBeforeLeaving);
});

function downloadSnapshot(project, state) {
  downloadProject(project);
  savedState = state;
  projectChanged();
  saveStatus.textContent = "Project download started";
}

async function saveProject(project, saveAs = false) {
  const state = JSON.stringify(readState());
  if (!projectBinding) {
    downloadSnapshot(project, state);
    return;
  }
  saveControl.disabled = true;
  saveStatus.textContent = "Saving project…";
  try {
    const response = await fetch("/save-project", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        event: project,
        binding: projectBinding,
        save_as: saveAs,
      }),
    });
    if (response.status === 204) {
      projectChanged();
      saveStatus.prepend("Save cancelled · ");
      return;
    }
    if (!response.ok) throw new Error(await response.text());
    const { key, version, path } = await response.json();
    projectBinding = { key, version };
    saveAsControl.hidden = false;
    storageMeta.dataset.name = path.split(/[\\/]/).pop();
    storageMeta.dataset.destination = path;
    savedState = state;
    projectChanged();
    history.replaceState(null, "", "/projects/" + key);
    if (!unsaved) saveStatus.textContent = "Saved " + path;
  } catch (error) {
    saveStatus.textContent = "Could not save. " + error.message + " ";
    if (JSON.stringify(readState()) !== state) return;
    if (storageMeta.hasAttribute("data-native")) return;
    const copy = document.createElement("button");
    copy.type = "button";
    copy.textContent = "Download a copy";
    copy.onclick = () => downloadSnapshot(project, state);
    saveStatus.append(copy);
  } finally {
    saveControl.disabled = false;
  }
}
