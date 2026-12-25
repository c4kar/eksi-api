"""
Unofficial Python client for eksisozluk.com.

Not affiliated with or endorsed by Ekşi Teknoloji ve Bilişim A.Ş.
Intended for personal and educational use only.
"""

from __future__ import annotations

import os
import re
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from .exceptions import EksiError, LoginRequiredError, NotFoundError, RateLimitedError

RETRY_STATUSES = frozenset({429, 502, 503, 504})


def _load_env() -> None:
    """Load key=value pairs from .env in CWD or repo root (zero-dependency)."""
    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parent.parent / ".env",
    ]
    for env_path in candidates:
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
        break


_load_env()


@dataclass
class Topic:
    """A topic (başlık) on eksisozluk.com."""

    slug: str
    title: str
    entry_count: int = 0
    topic_id: int | None = None


@dataclass
class Entry:
    """A single entry written by a user."""

    entry_id: int
    author: str
    author_id: int
    content: str
    date: str
    favorite_count: int = 0
    like_count: int = 0
    permalink: str = ""


@dataclass
class UserProfile:
    """A user (yazar) profile."""

    nick: str
    rank: str = ""
    entry_count: int = 0
    follower_count: int = 0
    following_count: int = 0
    biography: str = ""
    registration_date: str = ""
    badges: list[str] = field(default_factory=list)


BASE_URL = "https://eksisozluk.com"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": BASE_URL + "/",
}

XHR_HEADERS = {
    **HEADERS,
    "X-Requested-With": "XMLHttpRequest",
    "Accept": "text/html, */*; q=0.01",
}


class EksiSozlukClient:
    """
    Unofficial HTTP client for eksisozluk.com.

    Optional credentials (from .env or environment variables):
      EKSI_USERNAME   - e-mail / username
      EKSI_PASSWORD   - password
      EKSI_IQ_COOKIE  - optional pre-seeded `iq` session cookie value

    All read-only endpoints work without credentials.
    Login is only required for voting and autocomplete suggestions.
    """

    def __init__(
        self,
        request_delay: float = 0.0,
        timeout: int = 20,
        max_retries: int = 3,
        backoff_factor: float = 1.0,
    ) -> None:
        """
        Args:
            request_delay: Optional minimum delay (seconds) between HTTP requests.
            timeout: Default HTTP request timeout in seconds.
            max_retries: Retries on network errors and HTTP 429/502/503/504.
            backoff_factor: Base seconds for exponential backoff (1s, 2s, 4s...).
        """
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.request_delay = max(0.0, request_delay)
        self.timeout = timeout
        self.max_retries = max(0, max_retries)
        self.backoff_factor = max(0.0, backoff_factor)
        self._last_request_at = 0.0
        self._logged_in = False

        iq = os.environ.get("EKSI_IQ_COOKIE", "")
        if iq:
            self.session.cookies.set("iq", iq, domain="eksisozluk.com", path="/")

    def _throttle(self) -> None:
        if self.request_delay <= 0:
            return
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self.request_delay:
            time.sleep(self.request_delay - elapsed)
        self._last_request_at = time.monotonic()

    @staticmethod
    def _parse_retry_after(value: str | None) -> float | None:
        try:
            return float(value) if value is not None else None
        except ValueError:
            return None

    def _backoff(self, attempt: int, retry_after: float | None) -> None:
        delay = retry_after if retry_after is not None else self.backoff_factor * (2**attempt)
        time.sleep(min(delay, 60.0))

    def _raise_for_status(self, resp: requests.Response) -> None:
        status = resp.status_code
        if status < 400:
            return
        if status == 404:
            raise NotFoundError(f"404 Not Found: {resp.url}")
        if status == 429:
            raise RateLimitedError(
                f"429 Too Many Requests: {resp.url}",
                self._parse_retry_after(resp.headers.get("Retry-After")),
            )
        raise EksiError(f"HTTP {status}: {resp.url}")

    def _get(self, url: str, **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        attempt = 0
        while True:
            self._throttle()
            try:
                resp = self.session.get(url, **kwargs)
            except requests.RequestException as exc:
                if attempt >= self.max_retries:
                    raise EksiError(f"Request failed: {exc}") from exc
                self._backoff(attempt, None)
                attempt += 1
                continue
            if resp.status_code in RETRY_STATUSES and attempt < self.max_retries:
                self._backoff(attempt, self._parse_retry_after(resp.headers.get("Retry-After")))
                attempt += 1
                continue
            self._raise_for_status(resp)
            return resp

    def _post(self, url: str, **kwargs) -> requests.Response:
        self._throttle()
        kwargs.setdefault("timeout", self.timeout)
        return self.session.post(url, **kwargs)

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------
    def _get_csrf_token(self) -> str:
        """Fetch /giris and extract the ASP.NET anti-forgery token."""
        resp = self._get(f"{BASE_URL}/giris")
        soup = BeautifulSoup(resp.text, "html.parser")
        token_input = soup.find("input", {"name": "__RequestVerificationToken"})
        if not token_input:
            raise RuntimeError("CSRF token not found on /giris page")
        return token_input["value"]

    def login(
        self,
        username: str | None = None,
        password: str | None = None,
        return_url: str = "/",
    ) -> bool:
        """
        Log in to eksisozluk.com. Returns True on success.

        Credentials fall back to EKSI_USERNAME / EKSI_PASSWORD env vars.
        """
        username = username or os.environ.get("EKSI_USERNAME", "")
        password = password or os.environ.get("EKSI_PASSWORD", "")
        if not username or not password:
            raise ValueError(
                "Provide username/password or set EKSI_USERNAME / EKSI_PASSWORD in .env"
            )

        csrf = self._get_csrf_token()
        payload = {
            "__RequestVerificationToken": csrf,
            "UserName": username,
            "Password": password,
            "ReturnUrl": return_url,
        }
        resp = self._post(
            f"{BASE_URL}/giris",
            data=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            allow_redirects=True,
        )
        self._raise_for_status(resp)

        soup = BeautifulSoup(resp.text, "html.parser")
        rank_meta = soup.find("meta", {"name": "user-rank"})
        if rank_meta and rank_meta.get("content", "0") != "0":
            self._logged_in = True
            return True

        if soup.find("a", href=re.compile(r"^/biri/")):
            self._logged_in = True
            return True

        return False

    # ------------------------------------------------------------------
    # Feeds
    # ------------------------------------------------------------------
    def get_gundem(self, page: int = 1) -> dict:
        """Fetch gündem (trending topics)."""
        url = f"{BASE_URL}/basliklar/gundem"
        params = {"p": page} if page > 1 else {}
        resp = self._get(url, params=params, headers=XHR_HEADERS)
        return self._parse_index_page(resp.text, page)

    def get_debe(self) -> list[Topic]:
        """Fetch DEBE (yesterday's most-liked entries)."""
        resp = self._get(f"{BASE_URL}/debe", headers=XHR_HEADERS)
        soup = BeautifulSoup(resp.text, "html.parser")
        topics: list[Topic] = []
        for li in soup.select("ul.topic-list.partial li"):
            a = li.find("a")
            if not a:
                continue
            href = a.get("href", "")
            caption = a.find("span", class_="caption")
            title = caption.get_text(strip=True) if caption else a.get_text(strip=True)
            topics.append(Topic(slug=href, title=title))
        return topics

    def get_popular(self, page: int = 1) -> dict:
        """Fetch popular topics (/basliklar/m/populer)."""
        url = f"{BASE_URL}/basliklar/m/populer"
        params = {"p": page} if page > 1 else {}
        resp = self._get(url, params=params, headers=XHR_HEADERS)
        return self._parse_index_page(resp.text, page)

    def get_tarihte_bugun(self, page: int = 1) -> dict:
        """Fetch topics active on today's date in past years."""
        url = f"{BASE_URL}/basliklar/tarihte-bugun"
        params = {"p": page} if page > 1 else {}
        resp = self._get(url, params=params, headers=XHR_HEADERS)
        return self._parse_index_page(resp.text, page)

    def get_basiboslar(self, page: int = 1) -> dict:
        """Fetch random / uncategorized topics (başıboşlar)."""
        url = f"{BASE_URL}/basliklar/basiboslar"
        params = {"p": page} if page > 1 else {}
        resp = self._get(url, params=params, headers=XHR_HEADERS)
        return self._parse_index_page(resp.text, page)

    # ------------------------------------------------------------------
    # Channels
    # ------------------------------------------------------------------
    def get_channels(self) -> list[dict[str, str]]:
        """List all channels (kanallar)."""
        resp = self._get(f"{BASE_URL}/kanallar")
        soup = BeautifulSoup(resp.text, "html.parser")
        channels: list[dict[str, str]] = []
        seen: set[str] = set()
        for a in soup.select("a[href*='/basliklar/kanal/']"):
            href = a.get("href", "")
            if href in seen:
                continue
            seen.add(href)
            slug = href.rstrip("/").split("/")[-1]
            channels.append({"name": a.get_text(strip=True), "slug": slug, "url": href})
        return channels

    def get_channel_topics(self, channel_slug: str, page: int = 1) -> dict:
        """Fetch topics for a specific channel (e.g. 'spor', 'muzik', 'siyaset')."""
        url = f"{BASE_URL}/basliklar/kanal/{channel_slug}"
        params = {"p": page} if page > 1 else {}
        resp = self._get(url, params=params, headers=XHR_HEADERS)
        return self._parse_index_page(resp.text, page)

    # ------------------------------------------------------------------
    # Topic entries & single entry
    # ------------------------------------------------------------------
    def get_topic_entries(
        self,
        topic_slug: str,
        page: int = 1,
        sort: str = "",
        day: str | None = None,
        nick: str | None = None,
    ) -> dict:
        """
        Fetch entries for a topic.

        Args:
            topic_slug: e.g. "istanbul--32102" or "istanbul"
            page: 1-based page number
            sort: "" (chronological) or "popular"
            day: filter by date ("YYYY-MM-DD")
            nick: filter by author username
        """
        url = f"{BASE_URL}/{topic_slug.lstrip('/')}"
        params: dict = {}
        if page > 1:
            params["p"] = page
        if sort:
            params["a"] = sort
        if day:
            params["day"] = day
        if nick:
            params["nick"] = nick

        resp = self._get(url, params=params)
        return self._parse_topic_page(resp.text)

    def iter_topic_entries(
        self,
        topic_slug: str,
        sort: str = "",
        day: str | None = None,
        max_pages: int | None = None,
        delay: float = 1.0,
    ) -> Iterator[Entry]:
        """
        Iterate over entries for a topic page by page with a polite delay.

        Args:
            topic_slug: e.g. "istanbul--32102"
            sort: "" or "popular"
            day: filter by day ("YYYY-MM-DD")
            max_pages: cap the number of pages fetched
            delay: seconds to wait between pages (default: 1.0)
        """
        page = 1
        while True:
            result = self.get_topic_entries(topic_slug, page=page, sort=sort, day=day)
            yield from result["entries"]
            if page >= result["total_pages"]:
                break
            if max_pages and page >= max_pages:
                break
            page += 1
            if delay > 0:
                time.sleep(delay)

    def get_entry(self, entry_id: int) -> Entry | None:
        """Fetch a single entry by numeric ID."""
        resp = self._get(f"{BASE_URL}/entry/{entry_id}")
        result = self._parse_topic_page(resp.text)
        return result["entries"][0] if result["entries"] else None

    # ------------------------------------------------------------------
    # Search & autocomplete
    # ------------------------------------------------------------------
    def search(
        self,
        keywords: str,
        author: str = "",
        date_from: str = "",
        date_to: str = "",
        page: int = 1,
    ) -> dict:
        """Search topics using the advanced search form."""
        params: dict = {"SearchForm.Keywords": keywords}
        if author:
            params["SearchForm.Author"] = author
        if date_from:
            params["SearchForm.When.From"] = date_from
        if date_to:
            params["SearchForm.When.To"] = date_to
        if page > 1:
            params["p"] = page

        resp = self._get(f"{BASE_URL}/basliklar/ara", params=params, headers=XHR_HEADERS)
        return self._parse_index_page(resp.text, page)

    def quick_search(self, query: str) -> dict:
        """
        Quick search via GET /?q=...

        Returns {"type": "topic"|"search", "data": dict}.
        """
        resp = self._get(f"{BASE_URL}/", params={"q": query})
        if re.search(r"--\d+", resp.url):
            return {"type": "topic", "data": self._parse_topic_page(resp.text)}
        return {"type": "search", "data": self._parse_index_page(resp.text, 1)}

    def autocomplete_title(self, query: str) -> list[str]:
        """Get title autocomplete suggestions (returns [] unless logged in)."""
        resp = self._get(
            f"{BASE_URL}/autocomplete/title",
            params={"q": query},
            headers={**XHR_HEADERS, "Accept": "application/json"},
            timeout=10,
        )
        try:
            data = resp.json()
            return data if isinstance(data, list) else []
        except ValueError:
            return []

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    def get_user_profile(self, username: str) -> UserProfile:
        """Fetch a user profile (/biri/{username})."""
        resp = self._get(f"{BASE_URL}/biri/{username}")
        soup = BeautifulSoup(resp.text, "html.parser")

        profile = UserProfile(nick=username)

        rank_el = soup.find("p", class_="muted")
        if rank_el:
            profile.rank = rank_el.get_text(strip=True)

        stats = soup.select("#user-entry-stats li span")
        counts = [s for s in stats if s.get_text(strip=True).isdigit()]
        if len(counts) >= 1:
            profile.entry_count = int(counts[0].get_text(strip=True))
        if len(counts) >= 2:
            profile.follower_count = int(counts[1].get_text(strip=True))
        if len(counts) >= 3:
            profile.following_count = int(counts[2].get_text(strip=True))

        bio_el = soup.select_one("#profile-biography .content")
        if bio_el:
            profile.biography = bio_el.get_text(strip=True)

        reg_el = soup.find("div", class_="recorddate")
        if reg_el:
            profile.registration_date = reg_el.get_text(strip=True)

        for badge in soup.select(".user-profile-badge-item"):
            profile.badges.append(badge.get("title", ""))

        return profile

    def get_user_entries(self, username: str, page: int = 1) -> dict:
        """Fetch entries written by a user (/biri/{username}/usertopic)."""
        url = f"{BASE_URL}/biri/{username}/usertopic"
        params = {"p": page} if page > 1 else {}
        resp = self._get(url, params=params)
        return self._parse_topic_page(resp.text)

    # ------------------------------------------------------------------
    # Voting (requires login)
    # ------------------------------------------------------------------
    def vote_entry(self, entry_id: int, rate: int) -> bool:
        """Vote on an entry (rate: 1 for up, -1 for down; requires login)."""
        if not self._logged_in:
            raise LoginRequiredError("Login required for voting")
        resp = self._post(
            f"{BASE_URL}/entry/vote",
            json={"id": entry_id, "rate": rate},
            headers={"X-Requested-With": "XMLHttpRequest"},
            timeout=15,
        )
        return resp.ok

    def remove_vote_entry(self, entry_id: int) -> bool:
        """Remove a vote from an entry (requires login)."""
        if not self._logged_in:
            raise LoginRequiredError("Login required for voting")
        resp = self._post(
            f"{BASE_URL}/entry/removevote",
            json={"id": entry_id},
            headers={"X-Requested-With": "XMLHttpRequest"},
            timeout=15,
        )
        return resp.ok

    # ------------------------------------------------------------------
    # HTML parsing helpers
    # ------------------------------------------------------------------
    def _parse_index_page(self, html: str, page: int) -> dict:
        soup = BeautifulSoup(html, "html.parser")
        topics: list[Topic] = []
        for li in soup.select("ul.topic-list.partial li"):
            if "index-sponsored-slot" in li.get("class", []):
                continue
            a = li.find("a")
            if not a:
                continue
            href = a.get("href", "")
            slug = href.split("?")[0].lstrip("/")
            small = a.find("small")
            count = (
                int(small.get_text(strip=True))
                if small and small.get_text(strip=True).isdigit()
                else 0
            )
            if small:
                small.decompose()
            title = a.get_text(strip=True)

            topic_id_match = re.search(r"--(\d+)$", slug)
            topic_id = int(topic_id_match.group(1)) if topic_id_match else None

            topics.append(Topic(slug=slug, title=title, entry_count=count, topic_id=topic_id))

        pager = soup.find(id="pager") or soup.find(class_="pager")
        current_page = page
        total_pages = page
        if pager:
            try:
                current_page = int(pager.get("data-currentpage", page))
                total_pages = int(pager.get("data-pagecount", page))
            except (ValueError, TypeError):
                pass

        return {"topics": topics, "current_page": current_page, "total_pages": total_pages}

    def _parse_topic_page(self, html: str) -> dict:
        soup = BeautifulSoup(html, "html.parser")

        title_el = soup.find(id="title")
        topic_id = (
            int(title_el["data-id"])
            if title_el and title_el.get("data-id", "").isdigit()
            else 0
        )
        topic_slug = title_el.get("data-slug", "") if title_el else ""
        topic_title = title_el.get("data-title", "") if title_el else ""

        pager = soup.find("div", class_="pager") or soup.find(attrs={"data-currentpage": True})
        current_page = 1
        total_pages = 1
        if pager:
            try:
                current_page = int(pager.get("data-currentpage", 1))
                total_pages = int(pager.get("data-pagecount", 1))
            except (ValueError, TypeError):
                pass

        entries: list[Entry] = []
        for li in soup.select("ul#entry-item-list li[data-id]"):
            try:
                entry_id = int(li.get("data-id", 0))
                author = li.get("data-author", "")
                author_id = int(li.get("data-author-id", 0))
                favorite_count = int(li.get("data-favorite-count", 0))
                like_count = int(li.get("data-likecount", 0))

                content_el = li.find("div", class_="content")
                content = content_el.get_text(strip=True) if content_el else ""

                date_el = li.select_one("a.entry-date.permalink")
                entry_date = date_el.get_text(strip=True) if date_el else ""
                permalink = date_el.get("href", "") if date_el else f"/entry/{entry_id}"

                entries.append(
                    Entry(
                        entry_id=entry_id,
                        author=author,
                        author_id=author_id,
                        content=content,
                        date=entry_date,
                        favorite_count=favorite_count,
                        like_count=like_count,
                        permalink=permalink,
                    )
                )
            except (ValueError, TypeError):
                continue

        return {
            "topic_id": topic_id,
            "topic_title": topic_title,
            "topic_slug": topic_slug,
            "entries": entries,
            "current_page": current_page,
            "total_pages": total_pages,
        }
