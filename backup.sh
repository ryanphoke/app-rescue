#!/bin/bash
# nightly backup, runs from cron on the prod box
export AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
export AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
export PGPASSWORD='Inv3ntory!2023'

pg_dump -h localhost -U inventory_admin inventory > /tmp/backup.sql
aws s3 cp /tmp/backup.sql s3://acme-inventory-backups/backup.sql
