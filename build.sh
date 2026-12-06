#!/usr/bin/env bash
# Сборка на Render: зависимости без PyTorch + статика.
set -o errexit

pip install --upgrade pip
pip install -r requirements-prod.txt

python main.py collectstatic --no-input
