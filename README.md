# Counter Café POS

A local café pilot for Egypt, with EGP prices and Cairo timestamps. Python 3.9+ is the only runtime dependency. The bundled menu and stock quantities are examples.

## Start the register

Extract the ZIP and open a terminal in the extracted folder. On macOS or Linux:

```sh
export CAFE_MANAGER_PASSWORD='replace-this-with-a-unique-manager-password'
export CAFE_CASHIER_PASSWORD='replace-this-with-a-unique-cashier-password'
python3 server.py
```

On Windows PowerShell, set the variables with `$env:CAFE_MANAGER_PASSWORD = 'your-manager-password'` and `$env:CAFE_CASHIER_PASSWORD = 'your-cashier-password'`, then run `py -3 server.py`.

Open http://127.0.0.1:8765. Sign in as **manager** or **cashier** using the corresponding password. Passwords initialize once when the database is created. Use separate browser profiles to keep both accounts signed in on a single computer.

New installs store the database in `data/cafe.sqlite3`. The app also recognizes the earlier `cafe.sqlite3` alongside `server.py`. For a custom location, set `CAFE_DB` to its absolute path each time you run the server or updater.

## Update a Git checkout

Finish open checkouts and stop the café server. From the checkout, run `python3 update.py` (Windows: `py -3 update.py`). The updater checks for local source changes and creates a timestamped SQLite backup before pulling from the tracked branch. It accepts fast-forward updates only. Read any release notes, install dependency changes if needed, then restart the app. Inventory, receipts, accounts, menu settings, and submitted table orders use the same database. An order still in a browser cart should be completed before the restart.

### Move from the ZIP to Git

Stop the old server and keep the original folder as a backup. Clone the repository, create a `data` folder in the clone, and copy the old `cafe.sqlite3` to `data/cafe.sqlite3` before starting the new copy. If you already set `CAFE_DB`, use the same absolute path with the clone. Sign in with your existing accounts and verify your latest sale before switching the register.

For maintainers, tag tested releases and document dependency or database changes in the release notes. Put schema changes in forward migrations and test against a copy of a prior-version database before publishing. Use the backed-up database with the matching older app version if a future schema change needs to be rolled back.

Licensed under [MIT](LICENSE).

## Try the café workflow

1. As manager, open **Inventory** and note the Coffee beans quantity. Add ingredients or record stock adjustments there. Under **Menu**, edit products, prices and per-serving recipes.
2. As cashier, sell two Iced V60s. Select Cash and enter EGP 250. The demo order totals EGP 220 and the receipt shows EGP 30 change.
3. Open **Transactions** to view or print the receipt. Sign in as manager, refresh Inventory, and verify that Coffee beans dropped by 44 g and the history shows the sale.
4. Card and Wallet record payments you've collected separately. The browser print dialog prints the receipt.

This local pilot includes one account per role, one shared stock ledger, and sample prices. Live payment processing, Egyptian electronic receipt integration, configured tax handling, and multi-location management are outside this version. The browser needs a running server to process orders.

## Digital menu and table orders

Use Python 3.9+ for the core system. For downloadable QR codes, install the optional QR dependency with `python3 -m pip install -r requirements.txt` (Python 3.9+). On Windows use `py -3 -m pip install -r requirements.txt`.

Sign in as manager and open **Digital menu**. Set the café name, Instagram and Facebook links, and optionally save the existing FineDine menu URL as a shortcut. The built-in customer menu uses the active products and prices from **Menu**. Enable table ordering in the profile if customers should be able to submit dine-in orders.

Open the menu through the address that customers can actually reach before downloading a QR. A localhost QR works only on the computer running Counter. For a trusted private Wi-Fi pilot, start the server with `python3 server.py --host 0.0.0.0` and open it using that computer’s private IP from customer devices on the same network. For a social bio link and public access, use a publicly reachable HTTPS deployment with appropriate access controls. Keep this local pilot off the public internet as shipped.

A table QR prefills the table number. Customers submit an order and pay at the counter. Staff open **Table orders**, refresh the queue, and complete the order as a sale. The stock deduction happens at checkout. FineDine remains a separate service. Its existing menu URL is a shortcut and there is no live synchronization of FineDine orders or menu edits.

## Run a café with a laptop, iPad, and printer

| Equipment | Setup |
| --- | --- |
| Laptop | Run the server, keep the laptop powered and awake during service, and keep the terminal open. A checkout and its inventory deductions are saved on this laptop. |
| Wi-Fi router | Put the laptop and cashier iPad on the same trusted staff network. Use a DHCP reservation for the laptop if the router supports it. Keep port 8765 off the public internet. |
| iPad | Open Safari to the laptop's local IP and port, for example `http://192.168.1.25:8765`. Sign in as a cashier. The laptop's `127.0.0.1` address works only on the laptop. |
| Printer | For direct iPad printing, use an AirPrint-capable model reachable on the same network. For a USB printer, install it on the laptop and print from the laptop browser. |

**Start the server.** In the project directory, run `python3 server.py --lan` on macOS or Linux, or `py -3 server.py --lan` on Windows. Add `--empty` for a fresh café without sample stock and menu items. First-time setup prompts for the manager and cashier passwords if they were not supplied through environment variables. Existing installations keep their accounts and sales. On the laptop, open `http://127.0.0.1:8765`. On macOS, find the laptop IP under System Settings → Wi-Fi → Details → TCP/IP. On Windows, find it using `ipconfig`. If the iPad cannot connect, check staff Wi-Fi, the laptop's firewall, and whether the router isolates clients.

**Set up the business.** Sign in as manager. Use **Digital menu → Edit profile** to set the café name, social links, receipt footer, paper width, or optional card and wallet recording. Use **Staff** to create named accounts, reset the two demo passwords if applicable, and disable old accounts. Use **Inventory** and **Menu** to configure ingredients, prices and recipes.

**Test printing before service.** Open any sale receipt and tap **Print receipt**. Select the printer in the system dialog. For a thermal receipt printer, select matching paper in the printer settings and choose 58 mm or 80 mm in Counter. Test with a short ticket before relying on it. Existing transactions can be opened from **Transactions** and reprinted on the laptop. This release uses the system print dialog. Silent printing, ESC/POS direct commands, and cash-drawer triggering are outside this release.

**Review day-end sales.** The manager opens on **Analytics**, with today's totals in Cairo time. Change the date range, compare top items and sales by payment method, order type and cashier, or export the selected transactions as CSV. Figures track recorded sales and item counts. This release does not calculate profit, reconcile payment terminals, or issue Egyptian fiscal invoices.

**Back up and update.** Finish live checkouts and stop the server. Run `python3 update.py` before restarting. Keep periodic protected copies of the SQLite backup on a separate drive. If the laptop or local Wi-Fi is down, other devices cannot submit orders to it. Staff Wi-Fi is intended for the register and laptops. A public QR menu or ordering service needs separate HTTPS deployment and network planning.

### Product photos

In **Menu**, open an item and choose a photo before saving. The browser resizes the image to a maximum of 720 pixels on its longest side. The saved photo appears on the register and the public menu. To replace it, select a new photo. To remove it, choose **Remove photo** and save without selecting a new file. SQLite backups include the photos.

### Customer kiosk and two printouts

Keep the customer-facing kiosk signed out of staff accounts. On its iPad, open `http://<laptop-ip>:8765/menu?kiosk=1`. Enable ordering in **Digital menu → Edit profile** first. Customers choose dine in or takeaway, submit, and get an order number to give the cashier. A customer using a table QR can order from their own phone instead if they can reach the menu server.

On the staff iPad or another staff device, open `http://<laptop-ip>:8765` and sign in as a cashier. Open **Table orders** to see both table and kiosk orders. New orders refresh automatically while the browser is open. Before payment, open **Kitchen ticket → Print kitchen ticket** for the prep slip. Open the same order, record payment, and tap **Print customer receipt** for the second slip. After payment the receipt also has a **Kitchen copy** button. Each printout opens a separate system print dialog, where staff can choose one shared printer or two separate printers. Unpaid kitchen tickets contain quantities and item names without pricing.

The manager signs in on their own laptop or device at the same server address. All devices share the same orders and sales through the server. A dedicated customer iPad and a dedicated cashier iPad need two devices. With one iPad, use it for the customer kiosk and run the cashier on a laptop.

## Host one café online

The repository includes a [Render Blueprint](https://render.com/docs/infrastructure-as-code) for a single HTTPS service in Frankfurt with a persistent SQLite disk. Use one Blueprint and database per café. The Blueprint starts with an empty menu for a new café.

1. Sign in to Render, choose **New → Blueprint**, and connect this GitHub repository. Review the service and persistent disk charges before creating the Blueprint.
2. When prompted for environment secrets, create two different passwords of 16–128 characters for `CAFE_MANAGER_PASSWORD` and `CAFE_CASHIER_PASSWORD`. Enter them in Render's private fields. The initial account names are `manager` and `cashier`. After the first sign-in, named staff accounts can be created under **Staff**.
3. After the service is healthy, use its HTTPS address for both manager and cashier. Open `/menu` for the public menu and `/menu?kiosk=1` for the customer tablet. Enable ordering in **Digital menu** only when staff are ready to accept orders. Printer selection remains on the cashier iPad or laptop.
4. For a custom domain, attach it in Render and set `CAFE_PUBLIC_URL` to the exact HTTPS origin the café will use, for example `https://pos.example.com`. Host the app and customer menu on that same origin.
5. Before deploying a new version, make a backup from the service's Shell using `python update.py --backup-only`. Keep an encrypted or access-controlled copy outside the persistent disk. Deploy a reviewed Git commit manually at a quiet time. Updates continue to use the same disk. Treat a backup as confidential because it contains staff password hashes and café data.

The manager dashboard works remotely, and a hosted register needs an internet connection during service. The existing local café stays usable separately. For a live café with existing accounts and sales, plan a controlled SQLite migration before switching devices. Keep the source database until the destination's staff accounts, menu, latest sale and inventory have been verified.

### Self-hosting with Docker

The Dockerfile runs the app as UID/GID 10001. Mount an existing writable persistent directory and give that user access. Set `CAFE_HOSTED=1`, `CAFE_DB` to an absolute path in the mount, `CAFE_BACKUPS` to a persistent backup path, `CAFE_PUBLIC_URL` to your HTTPS origin, and the two initial passwords as runtime secrets. Set `PORT` to the internal port (default 8765). Route the public domain through an HTTPS reverse proxy and keep the raw app port private. Run one server instance per SQLite disk.
