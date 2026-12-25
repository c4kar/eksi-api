<p align="center">
  <img src="assets/logo.svg" alt="eksi-api logo" width="120" height="120" />
</p>

<h1 align="center">eksi-api</h1>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
  <a href="#disclaimer--legal-notice"><img src="https://img.shields.io/badge/status-unofficial-orange.svg" alt="Unofficial" /></a>
</p>

<p align="center">
  <a href="README.md">Türkçe</a> · <strong>English</strong>
</p>

---

A lightweight, typed, **unofficial** Python client for reading public data from [eksisozluk.com](https://eksisozluk.com) — covering gündem, DEBE, topic entries with pagination and filtering, search, user profiles, channels, and optional authenticated actions.

---

## Disclaimer & Legal Notice

> [!WARNING]
> **Unofficial Project — Not Affiliated with Ekşi Teknoloji**
>
> This project is an independent, unofficial client and is **not** affiliated with, endorsed by, or sponsored by **Ekşi Teknoloji ve Bilişim A.Ş.** All trademarks (`ekşi`, `ekşi sözlük`, `ekşi şeyler`, `sour times`) belong to their respective owners.

Before using this library, please note:

1. **Personal & Educational Use Only:** Under Ekşi Sözlük's [Terms of Use (Kullanım Koşulları)](https://eksisozluk.com/entry/19784395), site content is for personal, non-commercial use only unless you have written permission from Ekşi Teknoloji.
2. **Respect `robots.txt` & AI Restrictions:** Ekşi Sözlük's [`robots.txt`](https://eksisozluk.com/robots.txt) explicitly sets `Content-Signal: ai-train=no, search=yes, ai-input=no`. **Do not** use this client to build AI training datasets, RAG corpora, or commercial data products.
3. **Copyright & Privacy:** User entries and compilation rights are protected under Turkish copyright law (**FSEK**), and user profile data may be subject to **KVKK** (Personal Data Protection Law). Do not bulk-mirror, redistribute, or republish full topics or entries.
4. **Rate Limiting:** Be respectful of the site's infrastructure. Use `request_delay` and `delay` parameters to avoid sending high-volume traffic.
5. **Scope of MIT License:** The [MIT License](LICENSE) applies **solely to the source code in this repository** — not to any content, data, or trademarks belonging to Ekşi Sözlük or its authors. You are solely responsible for how you use this tool.

---

## Features

- **Feeds:** Gündem (trending), DEBE (yesterday's top entries), Popular, Tarihte Bugün, Başıboşlar
- **Topics & Entries:** Paginated entries, chronological & `popular` sorting, date (`day`) and author (`nick`) filters, single entry lookup, and a polite page-by-page iterator
- **Search & Autocomplete:** Advanced search (keywords, author, date range), quick search, and title autocomplete *(login required)*
- **Users:** Author profiles (rank, stats, bio, registration date, badges) and user entry feeds
- **Channels:** List all channels and fetch topics by channel slug
- **Typed Models:** Clean Python `dataclass` models (`Topic`, `Entry`, `UserProfile`)
- **Built-in Throttling:** Optional per-request delay (`request_delay`) and polite default pagination delay (`delay=1.0`)

---

## Installation

### Using `uv`

```bash
git clone https://github.com/c4kar/eksi-api.git
cd eksi-api
uv sync
```

### Using `pip`

```bash
git clone https://github.com/c4kar/eksi-api.git
cd eksi-api
pip install .
```

Or install directly from GitHub:

```bash
pip install "git+https://github.com/c4kar/eksi-api.git"
```

---

## Quick Start

All **read-only endpoints work without credentials**.

```python
from eksi_api import EksiSozlukClient

# Optional request_delay (in seconds) keeps traffic polite
client = EksiSozlukClient(request_delay=0.5)

# 1. Trending topics (Gündem)
gundem = client.get_gundem(page=1)
for topic in gundem["topics"][:5]:
    print(f"[{topic.entry_count}] {topic.title} ({topic.slug})")

# 2. Yesterday's best entries (DEBE)
for item in client.get_debe()[:5]:
    print(f"{item.title} -> {item.slug}")

# 3. Topic entries (paginated, filterable)
page = client.get_topic_entries("istanbul--32102", page=1)
for entry in page["entries"][:3]:
    print(f"#{entry.entry_id} @{entry.author} ({entry.date}): {entry.content[:100]}")

# Iterate across multiple pages with a polite 1s delay between pages
for entry in client.iter_topic_entries("istanbul--32102", max_pages=3, delay=1.0):
    print(entry.entry_id, entry.author)

# 4. Search
results = client.search("python", date_from="2024-01-01", date_to="2024-12-31")
for topic in results["topics"][:5]:
    print(topic.title)

# 5. User profile
profile = client.get_user_profile("ssg")
print(f"@{profile.nick} | {profile.rank} | {profile.entry_count} entries")

# 6. Channels
channels = client.get_channels()
spor = client.get_channel_topics("spor", page=1)
```

Run the built-in demo:

```bash
uv run python -m eksi_api
```

---

## Authentication (Optional)

Login is only needed for **voting** and **title autocomplete**. Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

```env
EKSI_USERNAME=your_email_or_username
EKSI_PASSWORD=your_password
EKSI_IQ_COOKIE=  # optional
```

```python
client = EksiSozlukClient()
if client.login():
    suggestions = client.autocomplete_title("istan")
    client.vote_entry(entry_id=6881, rate=1)
    client.remove_vote_entry(entry_id=6881)
```

> Never commit `.env` or session cookies to version control.

---

## API Reference

| Method | Endpoint | Auth | Description |
| :--- | :--- | :---: | :--- |
| `get_gundem(page=1)` | `GET /basliklar/gundem` | No | Trending topics with pagination |
| `get_debe()` | `GET /debe` | No | Yesterday's most-liked entries |
| `get_popular(page=1)` | `GET /basliklar/m/populer` | No | Popular topics |
| `get_tarihte_bugun(page=1)` | `GET /basliklar/tarihte-bugun` | No | This day in history |
| `get_basiboslar(page=1)` | `GET /basliklar/basiboslar` | No | Random / uncategorized topics |
| `get_channels()` | `GET /kanallar` | No | All available channels |
| `get_channel_topics(slug, page=1)` | `GET /basliklar/kanal/{slug}` | No | Topics in a channel |
| `get_topic_entries(slug, page, sort, day, nick)` | `GET /{slug}` | No | Entries for a topic (`sort="popular"`, `day="YYYY-MM-DD"`) |
| `iter_topic_entries(slug, ..., max_pages, delay=1.0)` | `GET /{slug}` | No | Generator across topic pages with polite delay |
| `get_entry(entry_id)` | `GET /entry/{id}` | No | Single entry by ID |
| `search(keywords, author, date_from, date_to, page)` | `GET /basliklar/ara` | No | Advanced topic search |
| `quick_search(query)` | `GET /?q={query}` | No | Exact topic redirect or search list |
| `get_user_profile(username)` | `GET /biri/{username}` | No | User profile metadata & stats |
| `get_user_entries(username, page=1)` | `GET /biri/{username}/usertopic` | No | Entries written by a user |
| `autocomplete_title(query)` | `GET /autocomplete/title` | Yes | Title autocomplete suggestions (`[]` if anonymous) |
| `login(username, password)` | `POST /giris` | — | Cookie + CSRF (`__RequestVerificationToken`) login |
| `vote_entry(entry_id, rate)` | `POST /entry/vote` | Yes | Upvote (`1`) or downvote (`-1`) an entry |
| `remove_vote_entry(entry_id)` | `POST /entry/removevote` | Yes | Remove vote from an entry |

---

## Data Models

### `Topic`
| Field | Type | Description |
| :--- | :--- | :--- |
| `slug` | `str` | URL slug (e.g. `"istanbul--32102"`) |
| `title` | `str` | Display title |
| `entry_count` | `int` | Entry count shown in list |
| `topic_id` | `int \| None` | Numeric topic ID parsed from slug |

### `Entry`
| Field | Type | Description |
| :--- | :--- | :--- |
| `entry_id` | `int` | Unique entry ID |
| `author` | `str` | Author username |
| `author_id` | `int` | Author numeric ID |
| `content` | `str` | Entry text |
| `date` | `str` | Creation/edit timestamp string |
| `favorite_count` | `int` | Favorite count |
| `like_count` | `int` | Like count |
| `permalink` | `str` | Relative URL (`/entry/{id}`) |

### `UserProfile`
| Field | Type | Description |
| :--- | :--- | :--- |
| `nick` | `str` | Username |
| `rank` | `str` | Rank label |
| `entry_count` | `int` | Total entries |
| `follower_count` | `int` | Followers |
| `following_count` | `int` | Following |
| `biography` | `str` | Profile bio |
| `registration_date` | `str` | Registration month/year |
| `badges` | `list[str]` | Profile badge titles |

---

## Caveats

- **HTML-based parsing:** Because `eksisozluk.com` does not provide a public API, this client parses server-rendered HTML and XHR partials. Markup changes on the site may break selectors.
- **Cloudflare protection:** Aggressive request rates may trigger Cloudflare challenges or IP blocks. Always configure a reasonable `request_delay`.
- **Popular sort (`sort="popular"`):** Returns today's top entries only (no multi-page pagination).

---

## Roadmap

### Done — v0.2: Robustness & Quality
- [x] Custom exceptions (`EksiError`, `NotFoundError`, `RateLimitedError`, `LoginRequiredError`)
- [x] Automatic retries with exponential backoff (`429`/`502`/`503`/`504`, `Retry-After` support)
- [x] Offline HTML-fixture-based `pytest` parser and HTTP tests
- [x] GitHub Actions CI (`ruff` + `pytest`, Python 3.10–3.13)
- [x] Typing support via `py.typed`

### Next
- [ ] Publish to PyPI (`pip install eksi-api`)
- [ ] Verify authenticated endpoints (`login`, voting, autocomplete) against a real account
- [ ] Dedicated data model for DEBE results (currently reuses `Topic` to carry an entry URL)
- [ ] Scheduled "canary" test that alerts when the site's HTML structure changes

### Considered on demand
Useful but not essential; they will be added as need and demand appear:
- CLI and async client (`httpx`)
- Disk cache, proxy support, built-in rate limiter
- Markdown/HTML output preserving `(bkz: ...)` and links
- Authenticated read-only features (favorites, notifications, inbox)
- Documentation site

### Out of Scope (Not Planned)
- Bulk dataset extraction, site mirroring, or building AI training data
- Attempts to bypass Cloudflare / bot protection
- Entry-posting or auto-voting bots (spam / manipulation risk)

> Have an idea? Open a topic in [Issues](https://github.com/c4kar/eksi-api/issues).

---

## Contributing

1. Fork the repo and create a branch: `git checkout -b feature/my-feature`
2. Make your changes; for parser changes, add a test using an offline HTML fixture
3. Run `uv run ruff check .` and `uv run pytest`, then open a Pull Request
4. **Do not include real entry / user data in tests or examples**

---

## License

Released under the [MIT License](LICENSE). See the [Disclaimer & Legal Notice](#disclaimer--legal-notice) above regarding third-party content and trademarks.
