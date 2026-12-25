"""Demo CLI for eksi_api (`python -m eksi_api`)."""

from .client import EksiSozlukClient


def main() -> None:
    client = EksiSozlukClient(request_delay=0.5)

    print("=" * 60)
    print("GÜNDEM (page 1)")
    print("=" * 60)
    gundem = client.get_gundem(page=1)
    print(f"Page {gundem['current_page']}/{gundem['total_pages']} | {len(gundem['topics'])} topics")
    for t in gundem["topics"][:5]:
        print(f"  [{t.entry_count:>4}]  {t.title}  ({t.slug})")

    print("\n" + "=" * 60)
    print("DEBE")
    print("=" * 60)
    debe = client.get_debe()
    print(f"{len(debe)} entries")
    for t in debe[:5]:
        print(f"  {t.title}  ->  {t.slug}")

    print("\n" + "=" * 60)
    print("TOPIC ENTRIES: istanbul--32102 (page 1)")
    print("=" * 60)
    topic = client.get_topic_entries("istanbul--32102", page=1)
    print(
        f"{topic['topic_title']} (id={topic['topic_id']}) "
        f"| Page {topic['current_page']}/{topic['total_pages']}"
    )
    for e in topic["entries"][:3]:
        print(
            f"  #{e.entry_id} @{e.author} ({e.date}) "
            f"| fav:{e.favorite_count} like:{e.like_count}"
        )
        print(f"    {e.content[:100]}...")

    print("\n" + "=" * 60)
    print("CHANNELS")
    print("=" * 60)
    channels = client.get_channels()
    print(f"{len(channels)} channels:", ", ".join(c["slug"] for c in channels[:10]))


if __name__ == "__main__":
    main()
