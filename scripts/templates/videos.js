// Keep the direct link usable without JavaScript or when opening a new tab.
{
    let stopCurrent;
    for (const clip of document.querySelectorAll(".clip")) {
        const preview = clip.querySelector(".clip-preview");
        const controls = clip.querySelector(".clip-controls");
        const close = controls.querySelector("button");
        preview.setAttribute("role", "button");
        preview.addEventListener("keydown", event => {
            if (event.key === " ") {
                event.preventDefault();
                preview.click();
            }
        });
        preview.addEventListener("click", event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
            event.preventDefault();
            if (stopCurrent) stopCurrent();

            const player = document.createElement("iframe");
            player.title = preview.getAttribute("aria-label");
            player.allow = "autoplay; encrypted-media; picture-in-picture";
            player.allowFullscreen = true;
            player.referrerPolicy = "strict-origin-when-cross-origin";
            player.src = "https://www.youtube-nocookie.com/embed/" + clip.dataset.video
                + "?autoplay=1&playsinline=1&hl=" + document.documentElement.lang;
            preview.hidden = true;
            preview.after(player);
            controls.hidden = false;
            player.focus({preventScroll: true});

            stopCurrent = () => {
                player.remove();
                preview.hidden = false;
                controls.hidden = true;
                stopCurrent = null;
            };
        });
        close.addEventListener("click", () => {
            stopCurrent();
            preview.focus();
        });
    }
}
