document.addEventListener("DOMContentLoaded", () => {
  const all = document.getElementById("select-all-history");
  if (!all) return;
  const boxes = [...document.querySelectorAll('input[name="trip_ids"]')];
  all.addEventListener("change", () => boxes.forEach(box => { box.checked = all.checked; }));
  boxes.forEach(box => box.addEventListener("change", () => {
    all.checked = boxes.length > 0 && boxes.every(item => item.checked);
  }));
});
