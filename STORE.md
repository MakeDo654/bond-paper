# Store listing (addons.thunderbird.net)

Distribution: On this site. Price: free. License: MIT. Platforms: Linux (tested), Thunderbird 128.
File: dist/bond-paper-1.1.0.xpi
Homepage and support: https://github.com/MakeDo654/bond-paper
Category: Appearance / Message and News Reading

Summary:
An engraved, three-column mail window. Messages open in one window instead of a new tab each time.

Description:
Bond Paper sets your mail like a share certificate: security paper, guilloche, double rules, serial-number red.
- A double-clicked message reuses one window, so tabs no longer pile up.
- Mailboxes, conversations newest first, and a reading pane, side by side.
- Icon buttons with tooltips.
- A preview line under each subject.
- Unsubscribe Stamp: leave a mailing list in one press, and see who writes most.
- Letter of Credit: a warning for a familiar name at a new address, or a changed IBAN.
- Your mail is read on your machine. No tracking. The one request made is the unsubscribe you press.
Disabling the add-on puts your settings back. Light design only.

Notes to reviewer:
One Experiment API (bondPaper.apply), because no WebExtension API can style the mail window, set where a
double-clicked message opens, or add a line to the message list. It registers two bundled stylesheets, patches
the message card to add the preview text, and sets seven preferences; all of it is undone on disable.
"https://*/*" is for one request only: the RFC 8058 one-click unsubscribe POST, sent when the user presses the
button. messagesModify is for the message display script that draws the warning.
No minified code; the .xpi is addon/ plus theme/ zipped by build.py.
