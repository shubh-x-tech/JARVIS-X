(() => {
  if (window.__jarvisXControllerStarted) return;
  window.__jarvisXControllerStarted = true;

  const SEARCH_KEY = "jarvisXSearchQuery";
  const PLAY_KEY = "jarvisXAutoPlay";
  let polling = false;

  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

  function report(data) {
    chrome.runtime.sendMessage({type: "result", data});
  }

  async function firstVideoUrl() {
    const start = Date.now();

    while (Date.now() - start < 30000) {
      const selectors = [
        "ytd-video-renderer a#video-title[href]",
        "a#video-title[href]",
        "ytd-video-renderer a#thumbnail[href]"
      ];

      for (const selector of selectors) {
        for (const link of document.querySelectorAll(selector)) {
          const href = link.getAttribute("href");
          if (!href) continue;

          const url = new URL(href, location.origin);
          if (url.pathname === "/watch" && url.searchParams.get("v")) {
            return url.href;
          }
        }
      }

      await wait(500);
    }

    throw new Error("No video result appeared. Check YouTube search results.");
  }

  async function openFirstResult() {
    const url = await firstVideoUrl();

    sessionStorage.setItem(PLAY_KEY, "1");
    location.assign(url);
  }

  async function finishPendingSearch() {
    const query = sessionStorage.getItem(SEARCH_KEY);
    if (!query || location.pathname !== "/results") return;

    sessionStorage.removeItem(SEARCH_KEY);

    try {
      await openFirstResult();
    } catch (error) {
      console.error("JARVIS X:", error);
    }
  }

  async function startPendingPlayback() {
    if (sessionStorage.getItem(PLAY_KEY) !== "1") return;
    if (location.pathname !== "/watch") return;

    const start = Date.now();
    while (Date.now() - start < 30000) {
      const video = document.querySelector("video");

      if (video && video.readyState >= 1) {
        try {
          await video.play();
          console.log("JARVIS X: Playback started.");
        } catch (error) {
          console.log("JARVIS X: Manual Play may be required.");
        }

        sessionStorage.removeItem(PLAY_KEY);
        return;
      }

      await wait(500);
    }

    sessionStorage.removeItem(PLAY_KEY);
    console.error("JARVIS X: Video player did not load.");
  }

  async function execute(command) {
    if (command.action === "play") {
      const query = (command.query || "").trim();
      if (!query) throw new Error("Please specify a video name.");

      if (location.pathname === "/results") {
        await openFirstResult();
        return "Opening the first video in this Chrome tab.";
      }

      sessionStorage.setItem(SEARCH_KEY, query);
      location.assign(
        "https://www.youtube.com/results?search_query=" +
        encodeURIComponent(query)
      );

      return "Opening YouTube search in your Chrome tab.";
    }

    if (command.action === "pause") {
      const video = document.querySelector("video");
      if (!video) throw new Error("No active YouTube video.");
      video.pause();
      return "Video paused.";
    }

    if (command.action === "resume") {
      const video = document.querySelector("video");
      if (!video) throw new Error("No active YouTube video.");
      await video.play();
      return "Playback resumed.";
    }

    if (command.action === "next") {
      const button = document.querySelector("button.ytp-next-button");
      if (!button) throw new Error("Next video is unavailable.");
      button.click();
      return "Next video requested.";
    }

    throw new Error("Unknown browser command.");
  }

  async function poll() {
    if (polling) return;
    polling = true;

    try {
      const response = await chrome.runtime.sendMessage({type: "poll"});
      const command = response && response.command;
      if (!command) return;

      try {
        const message = await execute(command);
        report({
          id: command.id,
          ok: true,
          message
        });
      } catch (error) {
        report({
          id: command.id,
          ok: false,
          message: String(error.message || error)
        });
      }
    } catch (error) {
      // Bridge unavailable; retry on the next poll.
    } finally {
      polling = false;
    }
  }

  finishPendingSearch();
  startPendingPlayback();
  setInterval(poll, 900);
})();
