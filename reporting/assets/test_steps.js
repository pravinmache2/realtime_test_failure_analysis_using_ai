window.toggleSteps = function (btn) {
    var content = btn.nextElementSibling;
    var icon = btn.querySelector(".toggle-icon");
    if (!content || !icon) {
        return;
    }
    if (content.classList.contains("expanded")) {
        content.classList.remove("expanded");
        icon.textContent = "▼";
    } else {
        content.classList.add("expanded");
        icon.textContent = "▲";
    }
};

window.toggleScreenshot = function (btn) {
    var screenshot = btn.nextElementSibling;
    if (!screenshot || !screenshot.classList.contains("step-screenshot")) {
        return;
    }
    if (screenshot.classList.contains("visible")) {
        screenshot.classList.remove("visible");
        btn.textContent = "Show Screenshot";
    } else {
        screenshot.classList.add("visible");
        btn.textContent = "Hide Screenshot";
    }
};

window.toggleAdditionalInfo = function (header) {
    var content = header.nextElementSibling;
    var toggle = header.querySelector(".step-additional-info-toggle");
    if (!content || !toggle) {
        return;
    }
    if (content.classList.contains("expanded")) {
        content.classList.remove("expanded");
        toggle.textContent = "▶";
    } else {
        content.classList.add("expanded");
        toggle.textContent = "▼";
    }
};
