# MongoDB assignment

## 1. What this is

You check the shop's app data in MongoDB, extract it to a Parquet file and analyse that file with DuckDB, with a Python script that can run in a pipeline. The data is in **your own free MongoDB Atlas cluster**.

**The task: `task.md`.** This README is the setup.

**Time:** about 20 minutes for steps 2–5 (cluster, install, settings), then work through the task at your own pace.

## 2. Create your free Atlas cluster

On https://cloud.mongodb.com (sign up for free):

1. **Create a cluster**: *Create* → choose the **Free** tier (formerly called `M0`), any provider and region → *Create*.[^deploy]
2. **Database user**: right after creating the cluster, Atlas asks you to create one (*Create Database User*). Choose a user name and a password and write them down: these are `MONGODB_USERNAME` and `MONGODB_PASSWORD`. This is **not** your Atlas login: "Database users are separate from Atlas users."[^users]
3. **Network access**: "Atlas only allows client connections to the cluster from entries in the project's IP access list."[^ip] In the same setup, click *Add My Current IP Address*. **Your home and the university have different IP addresses: add both.** Do it at home now, and again in class on the university network (*Network Access* → *Add Current IP Address*).
4. **Connection string**: on the cluster, *Connect* → *Drivers* → copy the string that starts with `mongodb+srv://`. It looks like `mongodb+srv://<db_username>:<db_password>@cluster0.abcde.mongodb.net/?...`.[^connect]

## 3. Install uv, then the packages

uv installs Python and the packages this assignment needs. Install it once:[^uv]

- macOS / Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

Then, in a new terminal, in this folder:

```bash
uv sync
```

"Syncing ensures that all project dependencies are installed and up-to-date with the lockfile."[^uvsync] It creates a `.venv/` folder here.

## 4. Your settings: `.env`

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

Open `.env` and fill in the four values:

| Setting | What to write |
|---|---|
| `MONGODB_USERNAME` | the **database user's** name from step 2.2 |
| `MONGODB_PASSWORD` | that user's password |
| `MONGODB_URI` | the connection string from step 2.4. Remove the `<db_username>:<db_password>@` part (or fill it in): the login comes from the two settings above |
| `MONGODB_DB` | the database the assignment uses: keep `shop_assignment`. **The notebook's first cell deletes and reloads it** |

`.env` holds your password: don't share it.

## 5. Open the notebook: it checks the settings and fills your database

```bash
uv run marimo edit explore.py
```

Its first cell checks `.env`, logs in to your cluster, and fills **your** database (`MONGODB_DB`) with the shop's data from `data/`. It prints `✓ database 'shop_assignment' loaded: orders 600, products 37, customers 38`, or one line saying what to fix (step 7). Re-run that cell whenever you want the data fresh.

(The same from a terminal: `uv run python -m setup.check_setup`, then `uv run python -m setup.load_data`.)

## 6. Work

- Try things in the notebook `explore.py` (step 5): its cells are working examples (find, count, `$group`, `$type`, `$unwind`, `$lookup`, filters from Python, running a query file, DuckDB on the Parquet file) to run, change and copy from
- Write the functions in `scripts/`, then run the pipeline: `uv run python main.py`

What to build: `task.md`.

## 7. If something goes wrong

| What you see | Fix |
|---|---|
| `No answer from the cluster within 10 s` (a timeout) | This network's IP address isn't allowed. Atlas → *Network Access* → *Add Current IP Address*. New network (home ↔ university) = new address.[^trouble] |
| In your own code (`uv run python main.py`): `ServerSelectionTimeoutError`, `SSL handshake failed` | The same: this network's IP address isn't allowed (see the row above). |
| `Authentication failed` | You used your Atlas login (e-mail). Use the **database user** from step 2.2 (your database users are listed in the Atlas left menu, where you can also reset a password).[^trouble] |
| `There is no .env file` / `Fill in ... in .env` | Step 4. |
| `MONGODB_URI still has a placeholder` | Remove `<db_username>:<db_password>@` from the URI. |
| `MONGODB_URI looks wrong` | Copy it again: *Connect* → *Drivers*. |
| `uv: command not found` | Open a new terminal after installing uv (step 3). |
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
[^uv]: uv docs, *Installing uv* (standalone installer). https://docs.astral.sh/uv/getting-started/installation/
[^uvsync]: uv docs, CLI reference, `uv sync`: "Update the project's environment."; "Syncing ensures that all project dependencies are installed and up-to-date with the lockfile." https://docs.astral.sh/uv/reference/cli/#uv-sync
[^trouble]: MongoDB Atlas docs, *Troubleshoot Connection Issues*: "Atlas allows client connections only from IP addresses and CIDR address ranges in the IP access list."; on failed authentication: "Check that you are using the correct username and password for your database user, and that you are connecting to the correct cluster." https://www.mongodb.com/docs/atlas/troubleshoot-connection/
[^free]: MongoDB Atlas docs, *Atlas Free Cluster Limits*: "Free clusters: 0.5 GB"; "Free clusters: 100 operations per second"; "Free clusters can only have a maximum of 500 connections."; "Aggregation pipelines on Free clusters can have a maximum of 50 stages."; "You can deploy at most one Free cluster per Atlas project."; "Atlas automatically pauses Free clusters after 30 days of inactivity where there are zero connections to the cluster." https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/
