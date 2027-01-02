#!/usr/bin/env bash
set -e

# https://docs.timescale.com/install/latest/self-hosted/installation-debian/

echo "# Install TimescaleDB"
sudo apt-get update
sudo apt-get install --yes --no-install-recommends apt-transport-https gnupg lsb-release postgresql-common wget
sudo YES=yes /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh
sudo wget --no-verbose --output-document=/usr/share/keyrings/timescaledb.asc https://packagecloud.io/timescale/timescaledb/gpgkey
echo "deb [signed-by=/usr/share/keyrings/timescaledb.asc] https://packagecloud.io/timescale/timescaledb/ubuntu/ $(lsb_release --codename --short) main" | sudo tee /etc/apt/sources.list.d/timescaledb.list
echo "=================================================="

echo "# Install psql"
sudo apt-get update
sudo apt-get install --yes timescaledb-2-postgresql-14
sudo systemctl restart postgresql
sudo --user=postgres psql
# Set password to `passw0rd`: \password postgres
# Quit: \q
echo "=================================================="

echo "# Set up postgresql.conf"
# Check: sudo nano /etc/postgresql/14/main/postgresql.conf

# shared_preload_libraries = 'timescaledb'
sudo perl -p -i -e "s/#shared_preload_libraries = ''/shared_preload_libraries = 'timescaledb'/" /etc/postgresql/14/main/postgresql.conf
# archive_mode = on
sudo perl -p -i -e "s/#archive_mode = off/archive_mode = on/" /etc/postgresql/14/main/postgresql.conf
# wal_level = replica
sudo perl -p -i -e "s/#wal_level = replica/wal_level = replica/" /etc/postgresql/14/main/postgresql.conf
# archive_command = 'cp %p /var/lib/postgresql/pg_wal_archive/%f'
sudo perl -p -i -e "s/#archive_command = ''/archive_command = 'cp %p \/var\/lib\/postgresql\/pg_wal_archive\/%f'/" /etc/postgresql/14/main/postgresql.conf

sudo --user=postgres mkdir /var/lib/postgresql/pg_wal_archive/
sudo systemctl restart postgresql
echo "=================================================="
