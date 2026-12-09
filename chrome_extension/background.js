chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "poll") {
    (async () => {
      try {
        const tabs = await chrome.tabs.query({
          active: true,
          lastFocusedWindow: true
        });
        if (!sender.tab || !tabs[0] || sender.tab.id !== tabs[0].id) {
          sendResponse({command: null});
          return;
        }
        const response = await fetch("http://127.0.0.1:8765/next");
        sendResponse(await response.json());
      } catch (error) {
        sendResponse({command: null});
      }
    })();
    return true;
  }

  if (message.type === "result") {
    fetch("http://127.0.0.1:8765/result", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(message.data)
    }).then(() => sendResponse({ok: true}))
      .catch(() => sendResponse({ok: false}));
    return true;
  }
});