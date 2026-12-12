# MongoDB assignment

## 1. What this is

You check the shop's app data in MongoDB, extract it to a Parquet file and analyse that file, with a Python script that can run in a pipeline. Use any tools you like. The data is in **your own free MongoDB Atlas cluster**.

**The task: `task.md`.** This README is the setup.

**Time:** about 20 minutes for steps 2–5 (cluster, packages, settings), then work through the task at your own pace.

## 2. Create your free Atlas cluster

On https://cloud.mongodb.com (sign up for free):

1. **Create a cluster**: *Create* → choose the **Free** tier (formerly called `M0`), any provider and region → *Create*.[^deploy]
2. **Database user**: right after creating the cluster, Atlas asks you to create one (*Create Database User*). Choose a user name and a password and write them down: these are `MONGODB_USERNAME` and `MONGODB_PASSWORD`. This is **not** your Atlas login: "Database users are separate from Atlas users."[^users]
3. **Network access**: "Atlas only allows client connections to the cluster from entries in the project's IP access list."[^ip] In the same setup, click *Add My Current IP Address*. **Your home and the university have different IP addresses: add both.** Do it at home now, and again in class on the university network (*Network Access* → *Add Current IP Address*).
4. **Connection string**: on the cluster, *Connect* → *Drivers* → copy the string that starts with `mongodb+srv://`. It looks like `mongodb+srv://<db_username>:<db_password>@cluster0.abcde.mongodb.net/?...`.[^connect]

## 3. Python and the packages

You need **Python 3.10 or newer**. Use any tool and editor you like (pip, uv, conda; Jupyter, VS Code, PyCharm). With pip, in a terminal, **in this folder**:

1. Make a virtual environment (once):[^venv]
   - macOS / Linux: `python3 -m venv .venv`
   - Windows: `py -m venv .venv`
2. Activate it (in every new terminal):[^venv]
   - macOS / Linux: `source .venv/bin/activate`
   - Windows, PowerShell: `.venv\Scripts\Activate.ps1`
   - Windows, cmd: `.venv\Scripts\activate.bat`
3. Install the packages:[^pip] `python -m pip install -r requirements.txt`

`requirements.txt` lists what the examples use: pymongo, certifi, python-dotenv, polars, duckdb and Jupyter. Want pandas instead of polars? Install it too (`pip install pandas pyarrow`).

## 4. Your settings: `.env`

Copy `.env.example` to a new file named `.env` in this folder:

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

Open `.env` in any text editor and fill in the four values:

| Setting | What to write |
|---|---|
| `MONGODB_USERNAME` | the **database user's** name from step 2.2 |
| `MONGODB_PASSWORD` | that user's password |
| `MONGODB_URI` | the connection string from step 2.4. Remove the `<db_username>:<db_password>@` part (or fill it in): the login comes from the two settings above |
| `MONGODB_DB` | the database the assignment uses: keep `shop_assignment`. **The notebook's first cell deletes and reloads it** |

`.env` holds your password: don't share it.

## 5. Open the notebook: it checks the settings and fills your database

Open `explore.ipynb` from this folder: in VS Code or PyCharm (choose the `.venv` Python as the kernel), or with `jupyter notebook explore.ipynb`.

Run the first two code cells. They check `.env`, log in to your cluster, and fill **your** database (`MONGODB_DB`) with the shop's data from `data/`. They print `OK: database 'shop_assignment' loaded: orders 600, products 37, customers 38`, or stop with one line saying what to fix (step 7). Run them again whenever you want the data fresh.

(The same from a terminal: `python -m setup.check_setup`, then `python -m setup.load_data`.)

## 6. Work

- Try things in `explore.ipynb`: its cells are working examples (find, count, `$group`, `$type`, `$unwind`, `$lookup`, filters from Python, running a query file, DuckDB on the Parquet file) to run, change and copy from.
- Write the pipeline, then run it from this folder: `python main.py`

What to build: `task.md`.

## 7. If something goes wrong

| What you see | Fix |
|---|---|
| `No answer from the cluster within 10 s` (a timeout), or in your own code `ServerSelectionTimeoutError`, `SSL handshake failed` | This network's IP address isn't allowed. Atlas > *Network Access* > *Add Current IP Address*. New network (home / university) = new address.[^trouble] |
| `Authentication failed` | You used your Atlas login (e-mail). Use the **database user** from step 2.2 (your database users are listed in the Atlas left menu, where you can also reset a password).[^trouble] |
| `CERTIFICATE_VERIFY_FAILED` (macOS) | Your Python can't find the system's certificates. Pass `tlsCAFile=certifi.where()` to `MongoClient` (as `setup/load_data.py` does), or, with Python from python.org, run *Install Certificates.command* in its Applications folder.[^tls] |
| `There is no .env file` | Step 4. On Windows the editor may have saved it as `.env.txt`: rename it to `.env` (turn on *View > File name extensions* to see it). |
| `Fill in ... in .env` | Step 4. |
| `MONGODB_URI still has a placeholder` | Remove `<db_username>:<db_password>@` from the URI. |
| `MONGODB_URI looks wrong` | Copy it again: *Connect* > *Drivers*. |
| `ModuleNotFoundError: No module named 'pymongo'` (or `polars`, `setup`, ...) | The notebook or terminal uses another Python. Activate `.venv` (step 3) or choose it as the notebook's kernel; open the notebook from this folder. |
| `python: command not found` / opens the Microsoft Store (Windows) | Use `py` instead of `python`, or install Python from python.org and tick *Add python.exe to PATH*. |
| `Activate.ps1 cannot be loaded because running scripts is disabled` (Windows) | Use cmd and `activate.bat`, or run once in PowerShell: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.[^venv] |
| `JSONDecodeError: ... line ..., column ...` | A typo in that query file: every key in double quotes, no comma after the last item, `true` / `false` / `null` in lower case. |

## 8. Free cluster limits

Enough for this assignment (the data is under 1 MB):[^free]

- storage: 0.5 GB;
- 100 operations per second;
- at most 500 connections;
- an aggregation pipeline can have at most 50 stages;
- one free cluster per Atlas project;
- "Atlas automatically pauses Free clusters after 30 days of inactivity where there are zero connections to the cluster." You can resume it from the Atlas page.

[^deploy]: MongoDB Atlas docs, *Deploy a Free Cluster*: "Atlas Free clusters (formerly known as `M0`)"; "You can deploy only one Free cluster per Atlas project." https://www.mongodb.com/docs/atlas/tutorial/deploy-free-tier-cluster/
[^users]: MongoDB Atlas docs, *Configure Database Users*: "Database users are separate from Atlas users. Database users have access to MongoDB databases, while Atlas users have access to the Atlas application itself." https://www.mongodb.com/docs/atlas/security-add-mongodb-users/
[^ip]: MongoDB Atlas docs, *Configure IP Access List Entries*: "Atlas only allows client connections to the cluster from entries in the project's IP access list." https://www.mongodb.com/docs/atlas/security/ip-access-list/
[^connect]: MongoDB Atlas docs, *Connect via Drivers*: "Click Connect for the cluster to which you want to connect."; "Select Drivers."; example `mongodb+srv://<db_username>:<db_password>@<clusterName>.mongodb.net/?retryWrites=true&w=majority`. https://www.mongodb.com/docs/atlas/driver-connection/
[^venv]: Python docs, *venv — Creation of virtual environments*: "Virtual environments are created by executing the `venv` module: `python -m venv /path/to/new/virtual/environment`"; activation: POSIX bash/zsh `source <venv>/bin/activate`, Windows cmd.exe `<venv>\Scripts\activate.bat`, PowerShell `<venv>\Scripts\Activate.ps1`. https://docs.python.org/3/library/venv.html
[^pip]: Python Packaging User Guide, *Installing Packages*: "Install a list of requirements specified in a Requirements File": `python3 -m pip install -r requirements.txt` (Windows: `py -m pip install -r requirements.txt`). https://packaging.python.org/en/latest/tutorials/installing-packages/
[^tls]: PyMongo docs, *Configure Transport Layer Security (TLS)*, CERTIFICATE_VERIFY_FAILED: "This often happens because OpenSSL can't access the system's root certificates, or because the certificates are out of date."; "If you use macOS, and if you're running Python v3.7 or later that you downloaded from python.org, run the following command to install root certificates: `open "/Applications/Python <YOUR PYTHON VERSION>/Install Certificates.command"`". https://www.mongodb.com/docs/languages/python/pymongo-driver/current/security/tls/
[^trouble]: MongoDB Atlas docs, *Troubleshoot Connection Issues*: "Atlas allows client connections only from IP addresses and CIDR address ranges in the IP access list."; on failed authentication: "Check that you are using the correct username and password for your database user, and that you are connecting to the correct cluster." https://www.mongodb.com/docs/atlas/troubleshoot-connection/
[^free]: MongoDB Atlas docs, *Atlas Free Cluster Limits*: "Free clusters: 0.5 GB"; "Free clusters: 100 operations per second"; "Free clusters can only have a maximum of 500 connections."; "Aggregation pipelines on Free clusters can have a maximum of 50 stages."; "You can deploy at most one Free cluster per Atlas project."; "Atlas automatically pauses Free clusters after 30 days of inactivity where there are zero connections to the cluster." https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/
