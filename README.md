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
