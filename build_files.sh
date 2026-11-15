#!/bin/bash
# Vercel deployment build script
echo "==> Installing Python dependencies..."
python3 -m pip install -r requirements.txt

echo "==> Collecting static assets via WhiteNoise..."
python3 manage.py collectstatic --noinput --settings=config.settings.production

echo "==> Build finished successfully."
