#!/usr/bin/env python3
# The mbox writer follows AlexG-78/thunderbird-apple-mail-theme (MIT, (c) its authors): see NOTICE.
"""Writes made-up mail for the headless Thunderbird test: gen-mails.py <inbox file>.
Next to the inbox it also writes a few more mailboxes, so the sidebar is not empty.
Every person, firm and address here is invented."""
import sys
import time
from datetime import datetime, timedelta
from email.header import Header
from email.utils import format_datetime, formataddr
from pathlib import Path

now = datetime.now().astimezone()
READ, REPLIED, FLAGGED, FORWARDED = 1, 2, 4, 0x1000

LETTER = """Dear Alex,

the proofs came back from the engraver this morning, and they are better than we hoped. The rosette holds its line even at the smallest size, and the red of the serial numbers sits exactly where the old certificates had it.

Three things before we print:

  1. The border chain is a touch heavy at the corners. He suggests thinning it by a hair.
  2. The paper sample marked B takes the ink best. It is the pale green one.
  3. We still need your signature for the plate.

Could you come by on Thursday? I will keep the proofs on the big table by the window, so you can see them in daylight.

With best regards,
Clara

Clara Whitfield
Whitfield & Daughters, Printers
"""

NEWSLETTER = """<html><body style="margin:0;background:#f4f1ea;font-family:Georgia,serif;color:#222">
<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:32px 16px">
<table width="560" cellpadding="0" cellspacing="0" style="background:#ffffff;border:1px solid #ddd6c8">
<tr><td style="padding:28px 36px 8px;font-size:12px;letter-spacing:2px;text-transform:uppercase;color:#8a7a5c">The Type Review &middot; Issue 48</td></tr>
<tr><td style="padding:0 36px 16px;font-size:30px;line-height:1.2">Why banknotes still trust a serif</td></tr>
<tr><td style="padding:0 36px 28px;font-size:16px;line-height:1.6">Hairlines are hard to copy and easy to read. This week: the long life of the Didone on documents of value, a visit to a rose engine, and five borders worth stealing.</td></tr>
</table></td></tr></table></body></html>"""

# sender, address, subject, age, status, body [, {"parent": index, "attach": name, "html": True, "cc": True}]
INBOX = [
    ("Clara Whitfield", "clara@whitfield.example", "The proofs are back from the engraver", timedelta(minutes=12), 0, LETTER),
    ("Northline Rail", "tickets@northline.example", "Your tickets to Lisbon, 14 January", timedelta(minutes=47), FLAGGED,
     "Thank you for travelling with us.\n\nYour tickets are attached. Seats 41 and 42, coach 7.", {"attach": "tickets.pdf"}),
    ("Jonas Weber", "jonas@example.net", "Re: Quarterly figures, final draft", timedelta(hours=2), 0,
     "Agreed. I moved the review to Thursday so there is time to check the totals once more.\n\nJonas", {"parent": 12, "cc": True}),
    ("Mia Schulz", "mia@example.org", "Dinner on Friday?", timedelta(hours=5), READ | FLAGGED,
     "Are you free on Friday evening? The new place around the corner has a table at eight."),
    ("Harbour Bank", "statements@harbourbank.example", "Your statement for November is ready", timedelta(days=1, hours=3), READ,
     "Your statement for last month is now available in online banking."),
    ("Émile Laurent", "emile@example.org", "Photos de Lisbonne", timedelta(days=1, hours=6), READ | REPLIED,
     "Voici les photos du voyage. Celle du tram jaune est ma préférée."),
    ("The Type Review", "letters@typereview.example", "Issue 48: why banknotes still trust a serif", timedelta(days=2), 0,
     NEWSLETTER, {"html": True}),
    ("Paul Becker", "paul@example.net", "Bike for sale", timedelta(days=3), READ | REPLIED,
     "Still interested in the bike? I can bring it over on Sunday."),
    ("Sophie Wagner", "sophie@example.org", "The recipe you asked for", timedelta(days=4), READ,
     "Here it is: 200 g flour, 2 eggs, a pinch of salt. The rest is in the attachment.", {"attach": "recipe.txt"}),
    ("Ahmed Karimi", "ahmed@example.com", "Notes from the workshop", timedelta(days=6), READ | FORWARDED,
     "My notes from Tuesday, as promised. The second half is the useful one."),
    ("Yuki Tanaka", "yuki@example.org", "Lunch next week", timedelta(days=9), READ,
     "Tuesday or Wednesday would suit me. You choose the place."),
    ("Dental Practice Lindqvist", "desk@lindqvist.example", "Reminder: your appointment at 10:00", timedelta(days=14), READ,
     "This is a reminder for your appointment tomorrow at 10:00."),
    # a conversation: Anna's draft, Jonas' reply (above), Anna's answer
    ("Anna Klein", "anna@example.org", "Quarterly figures, final draft", timedelta(days=1, hours=2), READ,
     "Here is the final draft. Please check the dates and the totals on page three.", {"cc": True}),
    ("Anna Klein", "anna@example.org", "Re: Quarterly figures, final draft", timedelta(minutes=58), 0,
     "Thursday works. I booked the small room.", {"parent": 2, "cc": True}),
    ("Max Fischer", "max@example.net", "Old photographs", timedelta(days=40), READ,
     "Found these in a box at my parents' place. Look how young we were."),
]
SENT = [
    ("Alex Example", "me@example.com", "Re: Bike for sale", timedelta(days=3), READ, "Sunday is fine. I am at home from ten."),
    ("Alex Example", "me@example.com", "Re: Photos de Lisbonne", timedelta(days=1, hours=5), READ, "Merci, elles sont magnifiques."),
]
DRAFTS = [("Alex Example", "me@example.com", "Signature for the plate", timedelta(hours=1), READ, "Dear Clara,\n\nThursday at three?")]
OTHERS = {"Archives": INBOX[7:9], "Junk": [], "Invoices": INBOX[4:5], "Travel": INBOX[1:2]}


def write(path, mails, to=("Alex Example", "me@example.com")):
    with open(path, "w", encoding="utf-8") as f:
        for i, (name, addr, subj, age, status, body, *rest) in enumerate(mails):
            more = rest[0] if rest else {}
            d = now - age
            f.write(f"From - {time.strftime('%a %b %d %H:%M:%S %Y', d.timetuple())}\n")
            f.write(f"X-Mozilla-Status: {status & 0xFFFF:04x}\nX-Mozilla-Status2: 00000000\n")
            f.write(f"Message-ID: <{path.name.lower()}{i}@example.invalid>\nDate: {format_datetime(d)}\n")
            f.write(f"From: {formataddr((name, addr))}\nTo: {formataddr(to)}\nSubject: {subj if subj.isascii() else Header(subj, 'utf-8').encode()}\n")
            if more.get("cc"):   # several recipients: the header offers Reply All
                f.write("Cc: Jonas Weber <jonas@example.net>, Anna Klein <anna@example.org>\n")
            if "parent" in more:   # a reply: thread it under the message it answers
                refs, p = [], more["parent"]
                while p is not None:
                    refs.insert(0, f"<{path.name.lower()}{p}@example.invalid>")
                    p = (mails[p][6] if len(mails[p]) > 6 else {}).get("parent")
                f.write(f"In-Reply-To: {refs[-1]}\nReferences: {' '.join(refs)}\n")
            f.write("MIME-Version: 1.0\n")
            kind = "text/html" if more.get("html") else "text/plain"
            if more.get("attach"):
                f.write(f'Content-Type: multipart/mixed; boundary="b"\n\n--b\nContent-Type: {kind}; charset=utf-8\nContent-Transfer-Encoding: 8bit\n\n')
            else:
                f.write(f"Content-Type: {kind}; charset=utf-8\nContent-Transfer-Encoding: 8bit\n\n")
            f.write(body.replace("\nFrom ", "\n>From ") + "\n\n")
            if more.get("attach"):
                f.write(f'--b\nContent-Type: text/plain; name="{more["attach"]}"\n'
                        f'Content-Disposition: attachment; filename="{more["attach"]}"\n\nFlour, eggs, salt.\n\n--b--\n\n')


if __name__ == "__main__":
    inbox = Path(sys.argv[1])
    write(inbox, INBOX)
    write(inbox.with_name("Sent"), SENT, to=("Paul Becker", "paul@example.net"))
    write(inbox.with_name("Drafts"), DRAFTS, to=("Clara Whitfield", "clara@whitfield.example"))
    for name, mails in OTHERS.items():
        write(inbox.with_name(name), mails)
