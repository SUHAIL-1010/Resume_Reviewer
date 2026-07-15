"""
web_search.py — SearXNG Web Search Integration for TalentTune-Lite

Queries a SearXNG instance to fetch live, up-to-date web results so that
the LLM agents can reference current information instead of relying on
outdated training data.
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

SEARXNG_URL = os.getenv("SEARXNG_URL", "http://localhost:8080")


def search_web(query: str, num_results: int = 5, categories: str = "general") -> list:
    """
    Search the web via SearXNG and return top results.

    Args:
        query: The search query string.
        num_results: Maximum number of results to return.
        categories: SearXNG categories (e.g., 'general', 'it', 'science').

    Returns:
        A list of dicts with keys: 'title', 'url', 'content' (snippet).
        Returns an empty list on failure.
    """
    try:
        params = {
            "q": query,
            "format": "json",
            "categories": categories,
        }
        response = requests.get(
            f"{SEARXNG_URL}/search",
            params=params,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()

        results = []
        for item in data.get("results", [])[:num_results]:
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "content": item.get("content", ""),
            })
        return results

    except requests.exceptions.ConnectionError:
        print(f"⚠️ SearXNG not reachable at {SEARXNG_URL}")
        return []
    except requests.exceptions.Timeout:
        print("⚠️ SearXNG request timed out")
        return []
    except Exception as e:
        print(f"⚠️ SearXNG search error: {e}")
        return []


def format_search_results(results: list) -> str:
    """
    Format search results into a text block that can be injected
    into an LLM prompt as additional context.

    Args:
        results: List of result dicts from search_web().

    Returns:
        A formatted string, or an empty string if no results.
    """
    if not results:
        return ""

    lines = ["📡 LIVE WEB SEARCH RESULTS (Latest Information):"]
    lines.append("=" * 50)
    for i, r in enumerate(results, 1):
        lines.append(f"\n{i}. {r['title']}")
        lines.append(f"   Source: {r['url']}")
        if r["content"]:
            lines.append(f"   Summary: {r['content']}")
    lines.append("\n" + "=" * 50)
    return "\n".join(lines)


def search_and_format(query: str, num_results: int = 5) -> str:
    """
    Convenience function: search + format in one call.

    Args:
        query: The search query.
        num_results: Max results.

    Returns:
        Formatted string of search results, or empty string on failure.
    """
    results = search_web(query, num_results)
    return format_search_results(results)


def is_searxng_available() -> bool:
    """
    Check if the SearXNG instance is reachable.

    Returns:
        True if SearXNG responds, False otherwise.
    """
    try:
        response = requests.get(f"{SEARXNG_URL}/", timeout=5)
        return response.status_code == 200
    except Exception:
        return False
