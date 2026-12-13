document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll('input[type="date"]').forEach(input => {
    if (!input.value) input.min = new Date().toISOString().slice(0, 10);
  });
  const swap = document.querySelector(".swap-btn");
  if (swap) {
    swap.addEventListener("click", () => {
      const source = document.querySelector('select[name="source"]');
      const destination = document.querySelector('select[name="destination"]');
      if (source && destination) {
        const sourceValue = source.value;
        source.value = destination.value;
        destination.value = sourceValue;
      }
    });
  }
  const boxes = document.querySelectorAll('input[name="trip_seat_ids"]');
  const count = document.getElementById("seat-count");
  function updateCount() {
    if (count) count.textContent = document.querySelectorAll('input[name="trip_seat_ids"]:checked').length;
  }
  boxes.forEach(box => box.addEventListener("change", updateCount));
  boxes.forEach(box => box.addEventListener("change", () => {
    const label = box.closest(".seat");
    if (label) label.classList.toggle("is-selected", box.checked);
  }));
  updateCount();

  const source = document.querySelector('select[name="source"]');
  const destination = document.querySelector('select[name="destination"]');
  if (source && destination) {
    source.addEventListener("change", () => {
      [...destination.options].forEach(option => {
        if (option.value) option.disabled = option.value === source.value;
      });
    });
  }
});
