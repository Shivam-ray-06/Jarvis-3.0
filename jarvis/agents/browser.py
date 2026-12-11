import httpx
import re
from bs4 import BeautifulSoup


class BrowserAgent:
    """Agent for browsing the web, searching information, and extracting page content."""
    
    def __init__(self):
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
        }

    def search_web(self, query: str, max_results: int = 5) -> str:
        """Searches the web via DuckDuckGo and returns concise snippets and links."""
        try:
            url = "https://html.duckduckgo.com/html/"
            data = {"q": query}
            
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                resp = client.post(url, data=data, headers=self.headers)
                resp.raise_for_status()
                
            soup = BeautifulSoup(resp.text, "html.parser")
            results = []
            
            for result in soup.find_all("div", class_="result__body")[:max_results]:
                title_el = result.find("a", class_="result__a")
                snippet_el = result.find("a", class_="result__snippet")
                if title_el:
                    title = title_el.get_text(strip=True)
                    href = title_el.get("href", "")
                    snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                    results.append(f"• Title: {title}\n  URL: {href}\n  Snippet: {snippet}")

            if not results:
                # Try simple results link extraction
                for a in soup.find_all("a", class_="result__url")[:max_results]:
                    results.append(f"• {a.get_text(strip=True)}: {a.get('href', '')}")

            if not results:
                return f"No search results found for: '{query}'."

            return "\n\n".join(results)
        except Exception as e:
            return f"Error searching the web: {e}"

    def fetch_page_content(self, url: str, max_chars: int = 6000) -> str:
        """Navigates to a URL and extracts clean textual content, with Playwright fallback."""
        # First attempt fast HTTP fetch
        try:
            with httpx.Client(timeout=12.0, follow_redirects=True) as client:
                resp = client.get(url, headers=self.headers)
                resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")
            # Strip non-content tags
            for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
                tag.decompose()

            text = soup.get_text(separator="\n")
            # Collapse excessive whitespace
            clean_text = re.sub(r'\n\s*\n', '\n\n', text).strip()
            if len(clean_text) > max_chars:
                clean_text = clean_text[:max_chars] + f"\n\n[Content truncated to {max_chars} characters...]"
            
            if clean_text:
                return clean_text
        except Exception:
            pass

        # Second attempt: Playwright if installed
        try:
            import importlib
            playwright_module = importlib.import_module("playwright.sync_api")
            sync_playwright = playwright_module.sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(url, timeout=15000)
                content = page.locator("body").inner_text()
                browser.close()
                if len(content) > max_chars:
                    content = content[:max_chars] + f"\n\n[Content truncated to {max_chars} characters...]"
                return content
        except ImportError:
            return f"Error fetching {url}: Page could not be loaded via standard HTTP, and Playwright is not installed."
        except Exception as e:
            return f"Error fetching {url}: {e}"
