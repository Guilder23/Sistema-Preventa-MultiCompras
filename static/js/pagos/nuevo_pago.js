(function () {
    var filterForm = document.getElementById("pagosFilterForm");
    var registerForm = document.getElementById("pagosRegisterForm");
    if (!filterForm || !registerForm) return;

    var registerButton = registerForm.querySelector('button[type="submit"]');
    var dirtyWarning = document.getElementById("previewDirty");
    var overlapWarning = document.getElementById("overlapWarning");
    var percentageInput = document.getElementById("porcentaje");
    var calculatedAmount = document.getElementById("montoCalculado");
    var rangeData = document.getElementById("rangosPagados");
    var paidRanges = rangeData ? JSON.parse(rangeData.textContent || "[]") : [];
    var previewValues = Array.prototype.map.call(
        filterForm.querySelectorAll("select, input"),
        function (input) { return input.value; }
    ).join("|");
    var totalSales = parseFloat(String(registerForm.dataset.total || "0").replace(",", "."));
    if (!Number.isFinite(totalSales) || totalSales < 0) totalSales = 0;
    var canRegister = registerForm.dataset.canRegister === "true";

    function currentValues() {
        return Array.prototype.map.call(
            filterForm.querySelectorAll("select, input"),
            function (input) { return input.value; }
        );
    }

    function hasOverlap(values) {
        var start = values[1];
        var end = values[2];
        if (
            !values[0] ||
            values[0] !== filterForm.dataset.preventistaId ||
            !start ||
            !end ||
            start > end
        ) return false;
        return paidRanges.some(function (range) {
            return start <= range.hasta && end >= range.desde;
        });
    }

    function updatePreviewState() {
        var values = currentValues();
        var dirty = values.join("|") !== previewValues;
        var overlap = hasOverlap(values);
        dirtyWarning.hidden = !dirty;
        overlapWarning.hidden = !overlap;
        registerButton.disabled = !canRegister || dirty || overlap;
    }

    filterForm.querySelectorAll("select, input").forEach(function (input) {
        input.addEventListener("change", updatePreviewState);
        input.addEventListener("input", updatePreviewState);
    });

    function updateAmount() {
        var percentage = parseFloat(String(percentageInput.value || "0").replace(",", "."));
        if (!Number.isFinite(percentage)) percentage = 0;
        var amount = totalSales * percentage / 100;
        if (!Number.isFinite(amount)) amount = 0;
        calculatedAmount.textContent = "Bs " + amount.toLocaleString("es-BO", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    percentageInput.addEventListener("input", updateAmount);
    updateAmount();
    updatePreviewState();
})();
