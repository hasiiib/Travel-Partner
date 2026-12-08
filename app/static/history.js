document.addEventListener("DOMContentLoaded", () => {
  const all = document.getElementById("select-all-history");
  if (all) {
    const boxes = [...document.querySelectorAll('input[name="trip_ids"]:not(:disabled)')];
    all.addEventListener("change", () => boxes.forEach(box => { box.checked = all.checked; }));
    boxes.forEach(box => box.addEventListener("change", () => { all.checked = boxes.length > 0 && boxes.every(item => item.checked); }));
  }
  const deletion = document.getElementById("history-delete-form");
  if (deletion) deletion.addEventListener("submit", event => {
    if (!document.querySelector('input[name="trip_ids"]:checked:not(:disabled)')) { event.preventDefault(); window.alert("Select at least one trip first."); }
    else if (!window.confirm("Remove selected entries from your personal history? Other travelers keep theirs.")) event.preventDefault();
  });
  const profileForm = document.getElementById("delete-profile-form");
  if (profileForm) profileForm.addEventListener("submit", event => {
    if (!window.confirm("Delete your private profile and anonymise your account? This cannot be undone.")) event.preventDefault();
  });
});
