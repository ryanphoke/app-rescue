# Inventory

Internal inventory app.

## Setup

1. Install Python 3 (I use 3.8)
2. Install postgres and create a db called `inventory` with user `inventory_admin` (password is in app.py)
3. `pip install -r requirements.txt` (if psycopg2 fails try psycopg2-binary, or install libpq-dev / brew install postgresql)
4. Open an SSH tunnel if you want the prod data: `ssh -i inventory-prod.pem -L 5432:localhost:5432 ubuntu@54.201.88.17`
5. `python app.py`
6. Go to localhost:5000

Works on my machine.

## Deploy

Run `./deploy.sh`. Get the pem file from Dave. If the site is down after, ssh in and run gunicorn again.

## Tests

TODO
