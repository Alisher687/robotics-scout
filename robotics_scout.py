import json
import os
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

KEYWORDS = [
    "robotics",
    "humanoid robots",
    "autonomous robots",
    "robot learning",
    "drones",
]
MAX_ARTICLES = int(os.getenv("MAX_ARTICLES", "10"))
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing. Add it to .env or GitHub Actions Secrets.")

client = genai.Client(api_key=GEMINI_API_KEY)


def load_json(filename, default):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(filename, data):
    temp = filename + ".tmp"
    with open(temp, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    os.replace(temp, filename)


def search_news(keyword):
    response = requests.get(
        "https://hn.algolia.com/api/v1/search",
        params={"query": keyword, "tags": "story", "hitsPerPage": 30},
        timeout=25,
    )
    response.raise_for_status()
    return response.json().get("hits", [])


def analyze_article(article):
    title = article.get("title") or "No title"
    url = article.get("url") or "No URL"
    story_text = article.get("story_text") or ""

    prompt = f"""
You are Robotics Scout, a careful robotics technology research analyst.
Analyze this Hacker News item. Do not invent facts. If the article body
is missing, clearly say the analysis is based only on the title, URL,
and available Hacker News metadata.

Title: {title}
URL: {url}
Hacker News text (may be empty): {story_text}

Write in English using these sections:
1. Short summary
2. Main technology or idea
3. Robotics relevance
4. Potential applications
5. Why it matters
6. Limitations / unanswered questions

Be concise and informative. Distinguish facts from inferences.
Do not claim to have read linked content that was not supplied.
"""
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2),
    )
    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")
    return response.text


def main():
    print("=" * 42)
    print("       ROBOTICS SCOUT — GEMINI")
    print("=" * 42)

    processed_ids = set(str(x) for x in load_json("processed.json", []))
    results = load_json("results.json", [])
    articles = {}

    for keyword in KEYWORDS:
        print(f"\nSearching: {keyword}")
        try:
            for hit in search_news(keyword):
                article_id = hit.get("objectID")
                if article_id:
                    articles[str(article_id)] = hit
        except requests.RequestException as error:
            print(f"Search error: {error}")

    new_articles = [
        (article_id, article)
        for article_id, article in articles.items()
        if article_id not in processed_ids
    ]
    print(f"\nFound {len(articles)} unique articles.")
    print(f"New articles: {len(new_articles)}")

    analyzed_count = 0
    for article_id, article in new_articles[:MAX_ARTICLES]:
        print(f"\nAnalyzing: {article.get('title', 'No title')}")
        try:
            summary = analyze_article(article)
            results.append({
                "id": article_id,
                "title": article.get("title"),
                "url": article.get("url"),
                "author": article.get("author"),
                "points": article.get("points"),
                "comments": article.get("num_comments"),
                "published_at": article.get("created_at"),
                "summary": summary,
                "analyzed_at": datetime.now(timezone.utc).isoformat(),
                "source": "Hacker News",
                "ai_model": GEMINI_MODEL,
            })
            processed_ids.add(article_id)
            analyzed_count += 1
            save_json("results.json", results)
            save_json("processed.json", sorted(processed_ids))
            print("Analysis completed and saved.")
        except Exception as error:
            print(f"Analysis failed for {article_id}: {error}")

    save_json("results.json", results)
    save_json("processed.json", sorted(processed_ids))
    print("\nROBOTICS SCOUT FINISHED")
    print(f"Analyzed this run: {analyzed_count}")
    print(f"Total saved: {len(results)}")


if __name__ == "__main__":
    main()