/**
 * Optional minimal UI helper script for EventFlow.
 * Contains ZERO backend logic and ZERO DSA implementations.
 * Only handles mobile drawer toggle, flash dismissal, confirm prompts,
 * and convenient student dropdown auto-fill on registration forms.
 */
(function () {
  "use strict";

  // Mobile sidebar drawer
  var menuBtn = document.getElementById("mobile-menu-btn");
  var sidebar = document.getElementById("sidebar");
  var overlay = document.getElementById("sidebar-overlay");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("open");
    if (overlay) overlay.classList.remove("active");
  }

  if (menuBtn && sidebar && overlay) {
    menuBtn.addEventListener("click", function () {
      sidebar.classList.toggle("open");
      overlay.classList.toggle("active");
    });
    overlay.addEventListener("click", closeSidebar);
  }

  // Dismissible flash alerts
  var closeBtns = document.querySelectorAll(".flash-close");
  for (var i = 0; i < closeBtns.length; i++) {
    closeBtns[i].addEventListener("click", function () {
      var alertEl = this.closest(".flash-alert");
      if (alertEl) alertEl.remove();
    });
  }

  // Confirmation prompt on destructive actions
  var confirmForms = document.querySelectorAll("form[data-confirm]");
  for (var j = 0; j < confirmForms.length; j++) {
    confirmForms[j].addEventListener("submit", function (event) {
      var message = this.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  }

  // Convenience auto-fill for Student Name & Email on the Registration form
  var studentSelect = document.getElementById("reg-student-select");
  if (studentSelect) {
    var namePreview = document.getElementById("reg-student-name");
    var emailInput = document.getElementById("reg-student-email");

    function syncStudentPreview() {
      var option = studentSelect.options[studentSelect.selectedIndex];
      if (!option || !option.value) {
        if (namePreview) namePreview.value = "";
        return;
      }
      if (namePreview) namePreview.value = option.getAttribute("data-name") || "";
      if (emailInput) emailInput.value = option.getAttribute("data-email") || "";
    }

    studentSelect.addEventListener("change", syncStudentPreview);
    if (studentSelect.value) syncStudentPreview();
  }

  // Show/hide linked list position input on Create Event form
  var insertMode = document.getElementById("insert-mode-select");
  var positionGroup = document.getElementById("position-input-group");
  if (insertMode && positionGroup) {
    function syncPositionVisibility() {
      positionGroup.style.display = insertMode.value === "position" ? "block" : "none";
    }
    insertMode.addEventListener("change", syncPositionVisibility);
    syncPositionVisibility();
  }
})();
