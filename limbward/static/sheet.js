/* exported highlightTerrainContact */
function highlightTerrainContact(report) {
  const index = report.querySelector('.contact-time[aria-pressed="true"]')
    ?.dataset.contact;
  const mark = report.querySelector("#inspect-terrain-" + index);
  mark?.classList.add("selected");
  const readout = report.querySelector("#crest-coordinate");
  if (readout) readout.textContent = mark?.dataset.label || "";
}

document.addEventListener("click", (event) => {
  const button = event.target.closest("tr")?.querySelector(".contact-time");
  if (!button || button.disabled) return;
  const select = button.getAttribute("aria-pressed") !== "true";
  const index = button.dataset.contact;
  for (const time of document.querySelectorAll(".contact-time")) {
    time.setAttribute(
      "aria-pressed",
      String(select && time.dataset.contact === index),
    );
  }
  const clock = document.getElementById("contact-utc");
  if (clock) {
    const selected = document.querySelector('[data-utc][aria-pressed="true"]');
    clock.value = selected?.dataset.utc || clock.defaultValue;
  }
  const report = document.getElementById("report");
  report
    .querySelectorAll('[id^="inspect-"].selected')
    .forEach((mark) => mark.classList.remove("selected"));
  if (select) {
    for (const panel of ["synoptic", "limb", "timeline"])
      document
        .getElementById("inspect-" + panel + "-" + index)
        ?.classList.add("selected");
  }
  highlightTerrainContact(report);
});
