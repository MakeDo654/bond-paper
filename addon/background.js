// Three columns and an open reading pane, set once on install. Later choices are the user's.
async function arrange() {
  for (const tab of await messenger.mailTabs.query({})) {
    await messenger.mailTabs.update(tab.tabId ?? tab.id, {
      layout: "vertical", messagePaneVisible: true,
    }).catch(console.error);
  }
}

messenger.bondPaper.apply().then(async () => {
  const { arranged } = await messenger.storage.local.get("arranged");
  if (!arranged) {
    await arrange();
    await messenger.storage.local.set({ arranged: true });
  }
});
