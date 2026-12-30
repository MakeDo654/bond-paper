# Store listing (addons.thunderbird.net)

Distribution: On this site. Price: free. License: MIT. Platforms: Linux (tested), Thunderbird 128.
File: dist/bond-paper-1.0.0.xpi
Homepage and support: https://github.com/MakeDo654/bond-paper
Category: Appearance / Message and News Reading

Summary:
An engraved, three-column mail window. Messages open in one window instead of a new tab each time.

Description:
Bond Paper sets your mail like a share certificate: security paper, guilloche, double rules, serial-number red.
- A double-clicked message reuses one window, so tabs no longer pile up.
- Mailboxes, conversations newest first, and a reading pane, side by side.
- Icon buttons with tooltips.
- Everything is local: no network requests, no tracking.
Disabling the add-on puts your settings back. Light design only.

Notes to reviewer:
One Experiment API (bondPaper.apply), because no WebExtension API can style the mail window or set where a
double-clicked message opens. It registers two bundled stylesheets and sets seven preferences, and restores
both on disable. No build step minifies anything; the .xpi is addon/ plus theme/ zipped by build.py.
To test: install, restart, double-click several messages.
