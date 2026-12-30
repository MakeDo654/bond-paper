# Bond Paper

An engraved mail window for Thunderbird 128: security paper, guilloche, double rules, serial-number red.

![Bond Paper](screenshots/inbox.png)

- **No more tab pile.** A double-clicked message opens in one window that is reused.
- **Three columns** like Apple Mail: mailboxes, conversations newest first, reading pane.
- **Icon buttons**, with tooltips.
- **Preview line** under each subject.
- **Unsubscribe Stamp:** a button on list mail, and a count of who writes most.
- **Letter of Credit:** a warning when a familiar name arrives from a new address, or a sender's IBAN changes.
- Your mail is read on your machine. No tracking. The one request the add-on makes is the unsubscribe you press.

The last three need the add-on; `install.py` gives the look only. The warnings are a second pair of eyes, not a
guarantee: they compare with earlier mail you still have, and they cannot see an IBAN inside a PDF.

## Install

**As an add-on:** download `bond-paper-1.1.0.xpi` from the releases page, then in Thunderbird open
Add-ons and Themes, click the gear, and choose *Install Add-on From File*. Restart Thunderbird once.
Disabling or removing the add-on puts your settings back.

**Without an add-on:** quit Thunderbird, then

    python3 install.py          # install
    python3 install.py remove   # put everything back

## Good to know

- Thunderbird 128 ESR only. Tested on Linux.
- Light design only.
- A folder that already has its own sort order keeps it. To change it: View > Sort by > Date, Descending.
- The layout change (three columns, reading pane on) is made once. What you change later stays.
- The add-on uses an Experiment API, because no standard API can style the window, choose where a
  message opens or add a line to the message list. So Thunderbird warns that it has full access. The code is in `addon/`, and it is short.

## Build and test

    node test/lib.test.js && node test/background.test.js
    python3 build.py                              # dist/bond-paper-1.1.0.xpi
    python3 test/shot.py screenshots/inbox.png    # headless, throwaway profile
    python3 test/shot.py out.png --addon          # the same with the .xpi

## More

![Writing](screenshots/compose.png)
![Nothing selected](screenshots/empty.png)

MIT licensed. Fonts are under the SIL Open Font License; see [NOTICE](NOTICE).
Not affiliated with Apple, Google or Mozilla.
