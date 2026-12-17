# E-commerce Analytics

This project is a Flask web application with a MySQL database. Flask serves the frontend and the JSON API from the same local server.

## Requirements

- Python 3.10 or newer
- MySQL Server 8.0 or newer, running locally or reachable over the network
- MySQL command-line client (optional if you use MySQL Workbench)

## Set up MySQL

1. Start MySQL Server.
2. From the project root, create the database and tables by running the schema in MySQL Workbench, or from Command Prompt:

   ```cmd
   mysql -u root -p < backend\db\schema.sql
   ```

   Enter your MySQL password when prompted. The schema creates the `ecommerce_analytics` database and its tables.
3. The application expects a MySQL account with permission to read the database. You can use an existing account or create a dedicated one in MySQL Workbench or the MySQL client.

## Configure the connection

Create a file named `backend/.env` with your own connection details:

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=ecommerce_analytics
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
```

For a remote MySQL server, set `DB_HOST` to that server's hostname or IP address, and make sure its network/firewall settings allow your computer to connect. Keep your real password private; do not commit `backend/.env` to source control.

## Install and run

In PowerShell, from the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python backend\run.py
```

If PowerShell blocks virtual-environment activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again. On systems without the `py` launcher, use `python -m venv .venv`.

Open <http://127.0.0.1:5000> in your browser. Stop the server with `Ctrl+C`.

## Data

The schema starts with empty tables. `backend/db/data.sql` contains optional sample data; run it after `schema.sql` if you want sample records. You can import it in MySQL Workbench, or from Command Prompt:

```cmd
mysql -u root -p ecommerce_analytics < backend\db\data.sql
```

Use the same MySQL username in the command that has permission to insert data. If you have not loaded data, the app can still run but its pages will have no records to display.

## SQL assessment examples

`backend/db/assessment_queries.sql` contains read-only examples for revenue by month, category, product and customer; product ratings and popularity; products bought together; customer order summaries; and data-integrity checks. Run the file in MySQL Workbench after loading the sample data.

## Verification

The offline unit tests use Python's built-in `unittest` library and do not need a database:

```powershell
cd backend
python -m unittest discover -s tests -v
```

To verify the configured MySQL database and the live read-only API, start MySQL, load the schema and sample data, configure `backend/.env`, then run:

```powershell
cd backend
python verify_project.py
```

The verification script checks table counts, sample revenue, key analysis routes and page responses. It only reads from the database.
The latest recorded run is in `VERIFICATION_RESULTS.md`; it distinguishes successful API/database checks from browser interactions that were not automated.

## Presentation

Open `presentation/index.html` in a browser. Use the left and right arrow keys to move between slides; use the print control to print or save the slide deck as a PDF. `DEMO_GUIDE.md` gives a short live demonstration sequence.
