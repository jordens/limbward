const picker = document.querySelector("#event-file");
picker?.addEventListener("change", () => {
  if (!picker.files.length) return;
  picker.form.inert = true;
  picker.form.dataset.progress = `Reading ${picker.files[0].name}…`;
  picker.form.requestSubmit();
});
window.addEventListener("pageshow", () => {
  if (picker) {
    picker.form.inert = false;
    picker.value = "";
  }
});
