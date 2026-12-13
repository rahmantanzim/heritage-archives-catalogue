# How to run the project

The project runs as two programs: a PostgreSQL database and a web server. Docker
starts both with one command.

## Start it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/), open and running.

**First time only:** in the project folder, make your settings file.

```sh
cp .env.example .env
```

**Every time:**

```sh
docker compose up -d --build --wait
```

When the command finishes, open **http://localhost:8000**.

The first run takes a few minutes, because it downloads PostgreSQL and Python.
Later runs take seconds. The command creates the tables and loads the 1,123 sample
records by itself.

| Address | What is there |
|---|---|
| http://localhost:8000 | Fix a file |
| http://localhost:8000/#search | Search the catalogue |
| http://localhost:8000/docs | Every API endpoint, with a form to try each one |

## Stop it

```sh
docker compose down
```

## A five-minute tour

1. **See the problem.** Open `data/sample/catalogue-256-posters.csv` in a text
   editor and go to line 10. `ঘবংঃষব ঘওউঙ` is meant to be "Nestle NIDO".
2. **Fix a file.** On the first page, upload that same file. 12 cells are fixed, and
   each one is shown before and after.
3. **Fix old Bengali.** Upload `data/sample/catalogue-190-242.csv`. 23 cells of
   unreadable Bijoy text become Bengali.
4. **Search it.** Open **Search the catalogue** and click `Nestle`. The record can now
   be found, and its original text is still shown.
5. **Search by subject.** Click `posters`. It finds Bengali posters that never use the
   word, through the archive's own subject index.
6. **See the accuracy.** This scores the conversion against 200 cells checked by hand
   (it needs the Python setup below):

   ```sh
   python -m ha_catalogue.evaluation data/eval/conversion_eval.csv
   ```

## If something goes wrong

| What you see | What to do |
|---|---|
| `Cannot connect to the Docker daemon` or `failed to connect to the docker API` | Open Docker Desktop, wait until it says it is running, and try again. |
| `port is already allocated` for the database | Another database is using that port. In `.env`, change `POSTGRES_PORT` to a free number such as `5434`, and change the same number inside `DATABASE_URL`. |
| `port is already allocated` for 8000 | In `.env`, set `API_PORT=8001` and open http://localhost:8001 instead. |
| `set POSTGRES_PASSWORD in .env` | The settings file is missing. Run `cp .env.example .env`. |
| The page opens but something fails | Run `docker compose logs api` and read the last lines. |
| You want a clean start | `docker compose down -v` deletes the database. The next start loads it again. |

## Run it with Python instead

Use this to change the code, or if Docker isn't working. It needs Python 3.12.

**First time only:**

```sh
python3.12 -m venv .venv
```
```sh
source .venv/bin/activate
```
```sh
pip install -e ".[dev]"
```

**Every time:** stop the Docker version first if it is running, because both use
port 8000.

```sh
source .venv/bin/activate
```
```sh
uvicorn ha_catalogue.api:create_app --factory --reload
```

**Fix a file** works without a database. **Search** needs one: see "Develop" in the
[README](../README.md#develop).

## Run the tests

```sh
pytest
```

The database tests are skipped unless `TEST_DATABASE_URL` is set. The README shows how.
