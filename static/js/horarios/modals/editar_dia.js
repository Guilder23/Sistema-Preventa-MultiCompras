$(function () {
    const modal = $("#modalEditarHorario");
    const form = document.getElementById("formHorarioDia");
    if (!modal.length || !form) return;

    modal.on("show.bs.modal", function (event) {
        const trigger = event.relatedTarget;
        if (!trigger) return;

        form.action = trigger.dataset.url;
        form.querySelector("[data-dia-titulo]").textContent = trigger.dataset.dia;
        form.querySelector("#id_habilitado").checked = trigger.dataset.habilitado === "true";
        form.querySelector("#id_hora_inicio").value = trigger.dataset.inicio;
        form.querySelector("#id_hora_fin").value = trigger.dataset.fin;
    });

    if (form.dataset.autoOpen === "true") {
        modal.modal("show");
    }
});
