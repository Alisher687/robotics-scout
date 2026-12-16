# Robotics Scout — Gemini

Searches Hacker News for robotics stories, analyzes new items with Google Gemini, saves JSON results, and commits them to GitHub.

## Local setup
1. Install Python 3.10+.
2. Run `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and add your key from https://aistudio.google.com/api-keys.
4. Run `python robotics_scout.py`.

## GitHub automation
Add a repository secret named `GEMINI_API_KEY` under Settings → Secrets and variables → Actions. Enable Actions. The workflow runs every three hours (UTC), or manually from the Actions tab.

Never commit `.env` or expose your API key. Gemini quotas, model availability, and pricing depend on Google's current terms. Hacker News may provide only a title and link; the program tells Gemini not to pretend it has the full article.\n