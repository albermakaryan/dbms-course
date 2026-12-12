"""Run a SQL statement that is MEANT to fail, and show the database's error message.

Only for the demos about errors. Every other statement in the notebook is a
plain SQL cell. Without this, a failing statement would stop its cell with a
Python traceback; here it shows the same message psql would print, in a red box.
"""
import marimo as mo


def show_error(connection, sql, lock_timeout=None):
    """Run one statement on a notebook connection; show its error, as psql would.

    lock_timeout (for example "3s"): wait at most this long for a locked row,
    then give up with an error, instead of waiting forever.
    """
    run = connection.execute if hasattr(connection, "execute") else connection.cursor().execute
    try:
        if lock_timeout:
            run(f"SET lock_timeout = '{lock_timeout}'")
        run(sql)
    except Exception as error:
        message = str(error).strip()
        if type(error).__module__.startswith("psycopg"):
            message = "ERROR:  " + message           # psql's prefix
        return mo.callout(mo.md(f"```text\n{message}\n```"), kind="danger")
    finally:
        if lock_timeout:
            try:
                run("RESET lock_timeout")
            except Exception:
                pass
    return mo.callout(mo.md("No error: the statement worked."), kind="warn")
