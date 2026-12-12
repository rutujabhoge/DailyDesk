document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-confirm]").forEach(form => {
    form.addEventListener("submit", event => {
      if (!confirm("Are you sure you want to delete this item?")) event.preventDefault();
    });
  });
  document.querySelectorAll(".flash").forEach(el => {
    setTimeout(() => { el.classList.add("fade-out"); }, 4000);
  });
  const menu = document.querySelector(".mobile-menu");
  const sidebar = document.querySelector(".sidebar");
  if (menu && sidebar) menu.addEventListener("click", () => sidebar.classList.toggle("open"));
});
