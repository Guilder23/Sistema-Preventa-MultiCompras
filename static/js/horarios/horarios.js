document.addEventListener("DOMContentLoaded", function () {
    const clock = document.querySelector("[data-bolivia-time]");
    if (!clock) return;

    const formatter = new Intl.DateTimeFormat("es-BO", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
        timeZone: "America/La_Paz",
    });

    const updateClock = function () {
        clock.textContent = formatter.format(new Date());
    };

    updateClock();
    window.setInterval(updateClock, 1000);
});
