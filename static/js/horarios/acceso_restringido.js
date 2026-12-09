document.addEventListener("DOMContentLoaded", function () {
    if (document.querySelector("[data-recargar-acceso]")) {
        window.setTimeout(function () {
            window.location.reload();
        }, 60000);
    }
});
