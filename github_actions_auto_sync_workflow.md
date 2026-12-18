name: Sync Garmin Connect to JSON

on:
  schedule:
    # รันอัตโนมัติทุกวัน เวลา 07:30 น. และ 21:30 น. (เวลาประเทศไทย UTC+7)
    - cron: '30 0 * * *'
    - cron: '30 14 * * *'
  workflow_dispatch: # กดรันเองได้ทุกเมื่อ

permissions:
  contents: write

jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install garminconnect
        run: pip install garminconnect

      - name: Run Garmin Sync Script
        env:
          GARMIN_EMAIL: ${{ secrets.GARMIN_EMAIL }}
          GARMIN_PASSWORD: ${{ secrets.GARMIN_PASSWORD }}
        run: python sync_garmin.py

      - name: Commit and push garmin-sync.json
        run: |
          git config --global user.name "github-actions[bot]"
          git config --global user.email "github-actions[bot]@users.noreply.github.com"
          git add garmin-sync.json
          git diff --quiet && git diff --staged --quiet || (git commit -m "Auto-update Garmin data" && git push)