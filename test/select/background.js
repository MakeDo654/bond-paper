// Headless test only: show the test inbox and select its newest message.
(async () => {
  const wait = () => new Promise(r => setTimeout(r, 500));
  for (let i = 0; i < 40; i++) {
    try {
      const folders = (await messenger.accounts.list(true)).flatMap(a => a.rootFolder?.subFolders ?? a.folders ?? []);
      const inbox = folders.find(f => f.type === "inbox");
      const tab = (await messenger.mailTabs.query({}))[0];
      await messenger.mailTabs.update(tab.tabId ?? tab.id, { displayedFolder: inbox });
      await wait();
      const list = (await messenger.messages.list(inbox.id ?? inbox)).messages.sort((a, b) => b.date - a.date);
      await messenger.mailTabs.setSelectedMessages(tab.tabId ?? tab.id, [list[0].id]);
      return;
    } catch (e) { console.log(e); await wait(); }
  }
})();
