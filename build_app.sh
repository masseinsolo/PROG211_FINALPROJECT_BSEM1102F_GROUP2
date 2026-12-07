#!/bin/bash
# Builds "SaloneCare.app" for macOS.
# Run once from the project folder:   bash build_app.sh
set -e
cd "$(dirname "$0")"

echo "1/3 Setting up the build environment..."
python3 -m venv buildenv
source buildenv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt pyinstaller

echo "2/3 Building the app (this takes a few minutes)..."
pyinstaller --noconfirm --clean --windowed \
  --name "SaloneCare" \
  --add-data "database/schema.sql:database" \
  --add-data "database/allergy_guard.sql:database" \
  --add-data "database/maternity.sql:database" \
  --add-data "database/auth.sql:database" \
  --add-data "database/indexes.sql:database" \
  launcher.py

echo "3/3 Done!"
echo "Your app is here: $(pwd)/dist/SaloneCare.app"
echo "Drag it into Applications, then double-click it to run the system."
open dist
