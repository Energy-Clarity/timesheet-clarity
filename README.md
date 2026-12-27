# Timesheet Clarity

A small timesheet and invoicing overview for freelancers and consultants. It runs on your own computer, in your browser.

- Month calendar per client: hours, location, kilometres, other costs and a comment per day. Weekends and public holidays are greyed out, with national holiday calendars for 32 European countries.
- Hourly rates per client and a km rate, each valid for a period.
- Overview of what is still to be invoiced, per client and per month or quarter. Mark it as invoiced in one step, or undo it.
- Fixed fees: enter the amount you really invoiced and compare it with your logged hours, including the actual rate per hour.
- Monthly timesheet per client as PDF, and an export of everything to CSV.

## Start

You need [Python](https://www.python.org/downloads/) 3.9 or newer. There is nothing else to install.

- **macOS:** double-click `start.command`
- **Windows:** double-click `start.bat`
- **Any system:** run `python3 app.py`

The page opens at http://localhost:8765. To stop the app, click **Stop** at the top of the page, or press Ctrl+C in the window it runs in.

### If macOS blocks `start.command`

macOS blocks scripts that a browser downloaded, unless Apple has checked them. You only need to solve this once, in one of these ways:

- **System Settings:** double-click `start.command` and close the warning. Then open **System Settings > Privacy & Security**, scroll down to **Security** and click **Open Anyway**.
- **Terminal:** remove the download mark from the folder, using the path where you put it:
  `xattr -dr com.apple.quarantine "/path/to/timesheet-clarity"`
- **Git:** get the tool with `git clone https://github.com/energy-clarity/timesheet-clarity.git` in Terminal instead of downloading the ZIP. Files from `git clone` do not get the download mark.

Only do this for software you trust. The code is short and open, so you can read it first.

On first use, open **Settings** to enter your company name, logo, clients and rates.

## Your data

- Everything is stored in `timesheet.db`, next to the app. To move the app, move the whole folder.
- `backups/` gets a copy on each day the app is started. The last 60 are kept. To restore one, stop the app and copy it over `timesheet.db`.
- The page only answers on your own computer, not on the network. There is no login, so do not put it on a public server as it is.
- `.gitignore` keeps the database and backups out of Git.

To use another port, set `TIMESHEET_PORT`, for example `TIMESHEET_PORT=9000 python3 app.py`.

## Licence

[MIT](LICENSE) © 2026 Energy Clarity BV
