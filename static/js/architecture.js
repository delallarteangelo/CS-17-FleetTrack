document.addEventListener("DOMContentLoaded", () => {
    const frame = document.getElementById("architectureFrame");

    if (!frame) return;

    let observer;

    function resizeFrame() {
        try {
            const doc = frame.contentDocument;

            if (!doc || !doc.body) return;

            frame.style.height =
                `${doc.body.scrollHeight + 4}px`;
        } catch (error) {
            console.warn("Architecture frame resize unavailable.");
        }
    }

    function initializeFrame() {
        if (observer) observer.disconnect();

        resizeFrame();

        if (frame.contentDocument?.body && window.ResizeObserver) {
            observer = new ResizeObserver(resizeFrame);
            observer.observe(frame.contentDocument.body);
        }
    }

    frame.addEventListener("load", initializeFrame);

    if (frame.contentDocument?.readyState === "complete") {
        initializeFrame();
    }

    window.addEventListener("resize", resizeFrame);
});