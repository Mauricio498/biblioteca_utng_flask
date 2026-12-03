document.addEventListener("DOMContentLoaded", () => {
  // Validación del navegador antes de enviar
  document.querySelectorAll("[data-validate-form]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!form.checkValidity()) {
        event.preventDefault();
        form.reportValidity();
      }
    });
  });

  // Confirmación para acciones delicadas (bajas, pérdidas, cancelaciones)
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  // En reportes: la fecha final no puede ser anterior a la inicial
  const fromDate = document.getElementById("fromDate");
  const toDate = document.getElementById("toDate");
  if (fromDate && toDate) {
    const validateDates = () => {
      toDate.setCustomValidity(
        fromDate.value && toDate.value && toDate.value < fromDate.value
          ? "La fecha final no puede ser anterior a la fecha inicial."
          : ""
      );
    };
    fromDate.addEventListener("change", validateDates);
    toDate.addEventListener("change", validateDates);
  }

  // Los avisos de éxito se ocultan solos; los de error se quedan
  document.querySelectorAll(".notice.success:not(.keep)").forEach((notice) => {
    window.setTimeout(() => notice.classList.add("notice-dismissed"), 8000);
  });
});
