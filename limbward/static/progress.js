/* exported fetchWithProgress */
// Navigation keeps the outgoing page visible until the planner returns HTML.
// Only the latest action may update its status, including after a retry.
const workStatus = document.querySelector("output.progress");
let stopWatching;

function showWork({ message, completed, total, unit }) {
  let text = message + "…";
  const singleStation = unit === "stations" && total === 1;
  if (completed != null && !singleStation) {
    const bytes = unit === "bytes";
    const scale = bytes && (total ?? completed) >= 1048576 ? 1048576 : 1;
    const format = (n) =>
      scale === 1 ? n.toLocaleString() : (n / scale).toFixed(2);
    text = message + " · " + format(completed);
    if (total) text += " of " + format(total);
    text += " " + (scale === 1 ? unit : "MiB");
    if (unit === "stations") text += " complete";
  }
  if (workStatus.textContent === text) return;
  workStatus.textContent = text;
  if (total && !singleStation) {
    const bar = document.createElement("progress");
    bar.max = total;
    bar.value = completed;
    bar.setAttribute("aria-label", message);
    workStatus.append(bar);
  }
}

function watchWork(key, initial) {
  stopWatching?.();
  if (initial && workStatus.textContent !== initial)
    workStatus.textContent = initial;
  let timer;
  let stopped = false;
  const stop = () => {
    stopped = true;
    clearTimeout(timer);
  };
  stopWatching = stop;
  async function poll() {
    try {
      const response = await fetch("/progress", {
        headers: { "X-Limbward-Progress": key },
        cache: "no-store",
      });
      if (response.status === 200) {
        const status = await response.json();
        if (stopped) return;
        if (!status.message) {
          workStatus.textContent = "";
          return;
        }
        showWork(status);
      }
    } catch {
      // The original request reports its own failure.
    }
    if (!stopped) timer = setTimeout(poll, 350);
  }
  timer = setTimeout(poll, 150);
  return stop;
}

async function fetchWithProgress(url, options) {
  const key = crypto.randomUUID();
  const stop = watchWork(key);
  try {
    return await fetch(url, {
      ...options,
      headers: { ...options.headers, "X-Limbward-Progress": key },
    });
  } finally {
    stop();
  }
}

document.addEventListener("formdata", (event) => {
  const message = event.target.dataset.progress;
  if (!message) return;
  // Browsers can construct the entry list twice for one navigation.
  const key = (event.target.dataset.workId ??= crypto.randomUUID());
  event.formData.set("progress", key);
  watchWork(key, message);
});
document.addEventListener("click", (event) => {
  const link = event.target.closest("a[data-progress]");
  if (
    link &&
    !event.defaultPrevented &&
    !event.ctrlKey &&
    !event.metaKey &&
    !event.shiftKey &&
    !event.altKey
  )
    watchWork(link.pathname + link.search, link.dataset.progress);
});
window.addEventListener("pagehide", () => stopWatching?.());
window.addEventListener("pageshow", (event) => {
  if (event.persisted && workStatus) workStatus.textContent = "";
});
