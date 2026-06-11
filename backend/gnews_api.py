import requests
import re
import html
import xml.etree.ElementTree as ET
from urllib.parse import urljoin

# 🔑 Replace with your GNews API key
API_KEY = "c0595f373e359664d8f7a5587a07edaf"

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

RSS_FEEDS_EN = [
    ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("Reuters", "https://feeds.reuters.com/reuters/worldNews"),
    ("NYTimes", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"),
]

RSS_FEEDS_HI = [
    ("BBC Hindi", "https://feeds.bbci.co.uk/hindi/rss.xml"),
]


# 🔍 Generate simple query (NO Ollama)
def generate_search_query(text):
    # Keep only plain word tokens so API query syntax remains valid.
    tokens = re.findall(r"\w+", text, flags=re.UNICODE)
    if not tokens:
        return "news"

    # Skip boolean-like operators that can break query grammar.
    blocked = {"and", "or", "not"}
    filtered = [t for t in tokens if t.lower() not in blocked]
    query_terms = (filtered or tokens)[:8]
    return " ".join(query_terms)


def _tokenize(text):
    return set(re.findall(r"\w+", text.lower()))


def _normalize_title_key(title):
    base = re.sub(r"\s+", " ", (title or "").strip().lower())
    return re.sub(r"[^\w\s]", "", base)


def _headline_overlap_score(user_text, article):
    title = article.get("title", "")
    description = article.get("description", "")
    source_text = f"{title} {description}".strip()

    user_tokens = _tokenize(user_text)
    article_tokens = _tokenize(source_text)

    if not user_tokens or not article_tokens:
        return 0.0

    common = user_tokens.intersection(article_tokens)
    return len(common) / max(1, len(user_tokens))


def _dedupe_articles(articles, max_items=10):
    deduped = []
    seen = set()

    for article in articles:
        title_key = _normalize_title_key(article.get("title", ""))
        if not title_key or title_key in seen:
            continue
        seen.add(title_key)
        deduped.append(article)

        if len(deduped) >= max_items:
            break

    return deduped


# 🌐 Fetch news from GNews API
def _search_gnews_api(query, language='en'):
    url = "https://gnews.io/api/v4/search"

    params = {
        "q": query,
        "lang": language,
        "max": 5,          # number of articles
        "apikey": API_KEY
    }

    try:
        response = requests.get(url, params=params, timeout=10, headers=DEFAULT_HEADERS)
        data = response.json()

        if "errors" in data:
            print("⚠️ API Error:", data["errors"])
            return []

        articles = data.get("articles", [])

        # Clean + filter
        cleaned = []
        for a in articles:
            if a.get("title"):
                cleaned.append({
                    "title": a["title"],
                    "description": a.get("description", ""),
                    "source": a.get("source", {}).get("name", "Unknown"),
                    "url": a.get("url", "")
                })

        return cleaned

    except Exception as e:
        print("⚠️ Request failed:", e)
        return []


def _extract_google_news_items(html_text, max_items=5):
    # Google News markup changes over time; this regex targets common article anchors.
    pattern = re.compile(
        r'<a[^>]+class="[^"]*JtKRv[^"]*"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
        re.IGNORECASE | re.DOTALL,
    )

    items = []
    for href, raw_title in pattern.findall(html_text):
        title = re.sub(r"<[^>]+>", "", raw_title)
        title = html.unescape(re.sub(r"\s+", " ", title)).strip()
        if not title:
            continue

        full_url = urljoin("https://news.google.com/", href)
        items.append(
            {
                "title": title,
                "description": "",
                "source": "Google News",
                "url": full_url,
            }
        )

        if len(items) >= max_items:
            break

    return items


def scrape_google_news(query, language='en', max_items=5):
    lang_spec = "hi" if language == "hi" else "en"
    region = "IN" if language == "hi" else "US"

    url = "https://news.google.com/search"
    params = {
        "q": query,
        "hl": f"{lang_spec}-{region}",
        "gl": region,
        "ceid": f"{region}:{lang_spec}",
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=DEFAULT_HEADERS,
            timeout=10,
        )
        response.raise_for_status()
        return _extract_google_news_items(response.text, max_items=max_items)
    except Exception as exc:
        print("⚠️ Google News fallback failed:", exc)
        return []


def _build_article(title, description, source_name, link):
    clean_title = html.unescape((title or "").strip())
    if not clean_title:
        return None

    return {
        "title": clean_title,
        "description": html.unescape((description or "").strip()),
        "source": source_name,
        "url": (link or "").strip(),
    }


def _extract_rss_channel_items(root, source_name):
    channel_items = []
    for item in root.findall(".//item"):
        article = _build_article(
            title=item.findtext("title"),
            description=item.findtext("description"),
            source_name=source_name,
            link=item.findtext("link"),
        )
        if article:
            channel_items.append(article)
    return channel_items


def _extract_rss_atom_items(root, source_name):
    atom_items = []
    for entry in root.findall(".//{*}entry"):
        link_el = entry.find("{*}link")
        link = ""
        if link_el is not None:
            link = link_el.attrib.get("href") or ""

        article = _build_article(
            title=entry.findtext("{*}title"),
            description=entry.findtext("{*}summary"),
            source_name=source_name,
            link=link,
        )
        if article:
            atom_items.append(article)
    return atom_items


def _extract_rss_items(xml_text, source_name):
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    channel_items = _extract_rss_channel_items(root, source_name)
    if channel_items:
        return channel_items

    return _extract_rss_atom_items(root, source_name)


def fetch_rss_news(query, language='en', max_items=5):
    feeds = RSS_FEEDS_HI if language == "hi" else RSS_FEEDS_EN
    if not feeds:
        return []

    query_tokens = _tokenize(query)
    ranked = []

    for source_name, feed_url in feeds:
        try:
            response = requests.get(feed_url, headers=DEFAULT_HEADERS, timeout=10)
            response.raise_for_status()
            items = _extract_rss_items(response.text, source_name)

            for article in items:
                article_tokens = _tokenize(
                    f"{article.get('title', '')} {article.get('description', '')}"
                )
                overlap = 0.0
                if query_tokens and article_tokens:
                    overlap = len(query_tokens.intersection(article_tokens)) / max(1, len(query_tokens))

                # Keep only sufficiently relevant RSS headlines.
                if overlap >= 0.2:
                    ranked.append((overlap, article))

        except Exception:
            continue

    ranked.sort(key=lambda x: x[0], reverse=True)
    return [article for _, article in ranked[:max_items]]


# 🌐 Multi-source fetch: GNews API + Google News fallback + RSS feeds
def search_news(query, language='en'):
    api_articles = _search_gnews_api(query, language=language)
    fallback_articles = []

    if not api_articles:
        print("ℹ️ GNews API empty, trying Google News fallback...")
        fallback_articles = scrape_google_news(query, language=language, max_items=5)

    rss_articles = fetch_rss_news(query, language=language, max_items=5)

    merged = api_articles + fallback_articles + rss_articles
    return _dedupe_articles(merged, max_items=10)


def fetch_gnews(user_text, language='english'):
    """
    Fetch related articles and return a simple API verdict.

    Verdict logic:
    - TRUE_SIGNAL: enough matching evidence found in API articles
    - WEAK_SIGNAL: articles found but overlap is weak
    - NOT_FOUND: no related articles from API
    """
    lang_code = "hi" if language == "hindi" else "en"
    query = generate_search_query(user_text)
    articles = search_news(query, language=lang_code)

    if not articles:
        return {
            "query": query,
            "verdict": "NOT_FOUND",
            "evidence_score": 0.0,
            "articles": []
        }

    scored = [
        {
            **article,
            "overlap_score": round(_headline_overlap_score(user_text, article), 4)
        }
        for article in articles
    ]

    scored.sort(key=lambda x: x["overlap_score"], reverse=True)
    relevant = [article for article in scored if article["overlap_score"] >= 0.18]
    top_score = relevant[0]["overlap_score"] if relevant else 0.0
    strong_count = sum(1 for article in relevant if article["overlap_score"] >= 0.3)

    if strong_count >= 2 or top_score >= 0.45:
        verdict = "TRUE_SIGNAL"
    elif relevant:
        verdict = "WEAK_SIGNAL"
    else:
        verdict = "NOT_FOUND"

    # Return only relevant evidence to avoid unrelated headlines in top results.
    output_articles = relevant[:10]

    return {
        "query": query,
        "verdict": verdict,
        "evidence_score": round(top_score, 4),
        "articles": output_articles
    }


# 🧪 Test module
if __name__ == "__main__":
    print("\n📰 GNews Fetch Test\n")

    user_text = input("Enter news: ")

    query = generate_search_query(user_text)
    print("\n🔎 Query:", query)

    articles = search_news(query)

    if articles:
        print(f"\n✅ Found {len(articles)} articles:\n")
        for i, a in enumerate(articles, 1):
            print(f"{i}. [{a['source']}] {a['title']}")
            print(f"   {a['description']}")
            print()
    else:
        print("❌ No articles found")