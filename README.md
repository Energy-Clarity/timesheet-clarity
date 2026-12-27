# Timesheet Clarity

A small timesheet and invoicing overview for freelancers and consultants. It runs on your own computer, in your browser, or on a NAS or home server for all your devices.

![The month calendar on a computer and on a phone](docs/overview.png)

- Month calendar per client: hours, location, kilometres, other costs and a comment per day. Weekends and public holidays are greyed out, with national holiday calendars for 32 European countries.
- Hourly rates per client and a km rate, each valid for a period.
- Overview of what is still to be invoiced, per client and per month or quarter. Mark it as invoiced in one step, or undo it.
- Fixed fees: enter the amount you really invoiced and compare it with your logged hours, including the actual rate per hour.
- A separate layout on phones, made for logging hours: choose a client, tap a day, fill in hours, location and comment.
- Monthly timesheet per client as PDF, and an export of everything to CSV.

<details>
<summary>More screenshots</summary>

**Invoiced:** totals per client, with the actual rate per hour, and every invoice.

![Overview of invoiced amounts per client and per invoice](docs/invoiced.png)

**On a phone:** tap a day and fill in the hours below it.

![Logging hours on a phone](docs/phone.png)

All names and amounts in the pictures are made up.

</details>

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
- `backups/` gets a copy every week, while the app runs or when you start it. The last 60 are kept. To restore one, stop the app and copy it over `timesheet.db`. For daily copies, set `TIMESHEET_BACKUP_DAYS=1`.
- The page only answers on your own computer, not on the network. To use it from other devices, see below.
- `.gitignore` keeps the database and backups out of Git.

To use another port, set `TIMESHEET_PORT`, for example `TIMESHEET_PORT=9000 python3 app.py`.

## On a NAS or home server

With Docker, the app runs on a server and you open it from any device in your network or VPN. It then asks for a password. Tested with Docker Compose; the paths below are for a Synology NAS with Container Manager.

1. Log in to the server with SSH and get the app:
   ```
   cd /volume1/docker
   curl -L https://github.com/energy-clarity/timesheet-clarity/archive/refs/heads/main.tar.gz | tar xz
   cd timesheet-clarity-main
   mkdir -p data
   cp .env.example .env
   sed -i "s/^PUID=.*/PUID=$(id -u)/; s/^PGID=.*/PGID=$(id -g)/" .env
   ```
2. Optional: to open the app by name instead of by IP address, see [Open it by name](#open-it-by-name-for-example-with-tailscale).
3. To bring existing data, stop the app on your computer and copy `timesheet.db` to the `data` folder, before the first start.
4. Start it and choose a password:
   ```
   sudo docker compose up -d --build
   sudo docker compose exec timesheet python app.py --set-password
   ```
5. Open `http://<IP address of the server>:8765`.

### Example

From a Mac, for a NAS at `192.168.1.50` with user `alex`, bringing along an existing database. Replace both with your own.

On the Mac, in the folder of the app, after clicking **Stop**:
```
ssh alex@192.168.1.50 "mkdir -p /volume1/docker/timesheet-clarity-main/data"
ssh alex@192.168.1.50 "cat > /volume1/docker/timesheet-clarity-main/data/timesheet.db" < timesheet.db
```
On the NAS, after `ssh alex@192.168.1.50`:
```
cd /volume1/docker
curl -L https://github.com/energy-clarity/timesheet-clarity/archive/refs/heads/main.tar.gz | tar xz
cd timesheet-clarity-main
cp .env.example .env
sed -i "s/^PUID=.*/PUID=$(id -u)/; s/^PGID=.*/PGID=$(id -g)/" .env
sudo docker compose up -d --build
sudo docker compose exec timesheet python app.py --set-password
```
Then open `http://192.168.1.50:8765`.

### Open it by name, for example with Tailscale

With [Tailscale](https://tailscale.com) on the server and on your own devices, you can also open the app away from home. The Tailscale IP address of the server works straight away: `http://100.x.y.z:8765`. A name has to be allowed first. For a server that Tailscale shows as `nas.tail1234.ts.net`, run this in the app folder:
```
sed -i "s/^NAMES=.*/NAMES=nas,nas.tail1234.ts.net/" .env
sudo docker compose up -d
```
Check it on the server. `200` is good, `403` means that the name is not allowed yet:
```
curl -s -o /dev/null -w "%{http_code}\n" -H "Host: nas:8765" http://127.0.0.1:8765/
```
Then open `http://nas:8765` on a device with Tailscale switched on. Names need MagicDNS, which you can switch on in the Tailscale admin page under DNS. The browser may say "Not secure": it only sees `http`, but Tailscale encrypts the connection.

### Good to know

**Update:** repeat the `curl` line in `/volume1/docker`, then run `sudo docker compose up -d --build` in the app folder. Your `data` folder and `.env` stay.

**Forgot the password:** run the `--set-password` line again.

**It does not start:** `sudo docker compose ps` should show "Up". If it shows "Restarting", `sudo docker compose logs --tail 15` tells you why.

**Backups:** `data/backups` gets a weekly copy on the same disk. Include the `data` folder in the backup of the server itself.

**Outside your home:** use a VPN such as Tailscale. Do not forward the port on your router: the app has one shared password, no two-step verification and no HTTPS of its own.

The database on the server and the one on your computer are separate and are not synchronised.

## Licence

[MIT](LICENSE) © 2026 Energy Clarity BV
