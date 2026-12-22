# Bazaarly PK — Instagram Reels Auto-Scheduler

Automated direct Instagram Reels scheduler for **@bazaarly.pk.official** powered by Meta Graph API v22.0 + GitHub Actions (100% free tier).

## Features
- **No 10-post queue limit** (Meta Graph API supports up to 100 posts/24h; recommended cadence is every 2 hours).
- **Custom 30% OFF Thumbnails (`cover_url`)** on every published Reel.
- **GitHub Actions Cron (`*/30 * * * *`)** automatically publishes due Reels from `queue.json` and records the live Instagram permalink.
- **Web Dashboard (`index.html`)** displays Scheduled, Published, and Failed Reels in PKT.

## Required Repository Secrets
Add these under **Settings → Secrets and variables → Actions**:
- `IG_ACCESS_TOKEN` — Never-expiring Meta System User access token (`Bazaarly PK Bot`).
- `IG_USER_ID` — Instagram Business Account ID (`17841472584843435`).
