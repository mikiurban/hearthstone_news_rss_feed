import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from lxml import html as lxml_html

# Configuration

RSS_SOURCE_LINK = "https://mikiurban.github.io/hearthstone_news_rss_feed/"

hearthstone_data = {
    "json_source": "https://hearthstone.blizzard.com/en-us/api/blog/articlelist/?page=1&pagesize=24",
    "output_file": "playhearthstone_feed.xml",
    "site_title": "Playhearthstone.com news",
    "site_link": "https://playhearthstone.com/en-us/news",
    "site_description": "Fan-curated rss of official news releases"
}

magicstory_data = {
    "html_source": "https://magic.wizards.com/en/news/magic-story",
    "output_file": "magicstory_feed.xml",
    "site_title": "Magic Story",
    "site_link": "https://magic.wizards.com/en/news/magic-story",
    "site_description": "Stories from the world of Magic: The Gathering"
}

magicarchive_data = {
    "html_source": "https://magic.wizards.com/en/news/archive",
    "output_file": "magicarchive_feed.xml",
    "site_title": "Magic Archive",
    "site_link": "https://magic.wizards.com/en/news/archive",
    "site_description": "Archive of all Magic: The Gathering articles"
}

mtgo_data = {
    "html_source": "https://www.mtgo.com/archive",
    "output_file": "mtgo_com_feed.xml",
    "site_title": "Magic Online",
    "site_link": "https://www.mtgo.com/archive",
    "site_description": "Stories from the Magic: The Gathering Online game"
}


def fetch_hearthstone_data():
    json_source = hearthstone_data["json_source"]
    if json_source.startswith("http"):
        with urllib.request.urlopen(json_source) as response:
            articles = json.loads(response.read().decode())
    else:
        with open(json_source, "r", encoding="utf-8") as f:
            articles = json.load(f)

    if articles:
        build_date = datetime.fromtimestamp(articles[0]["publish"] / 1000, tz=timezone.utc)
    else:
        build_date = datetime.now(timezone.utc) - timedelta(days=7)

    items = []
    for article in articles:
        pub_date = datetime.fromisoformat(
            article["publish_details"]["time"].replace("Z", "+00:00")
        )
        link = article.get("defaultUrl", hearthstone_data["site_link"])
        items.append({
            "title": article.get("title", "No Title"),
            "link": link,
            "description": article.get("summary", ""),
            "guid": link,
            "pub_date": format_datetime(pub_date),
            "image_url": article["thumbnail"]["url"],
            "image_mimeType": article["thumbnail"]["mimeType"],
            "image_size": str(article["thumbnail"]["size"])
        })

    return {
        "title": hearthstone_data["site_title"],
        "description": hearthstone_data["site_description"],
        "link": hearthstone_data["site_link"],
        "last_build_date": format_datetime(build_date),
        "output_file": hearthstone_data["output_file"],
        "items": items
    }

def fetch_magic_story_data(source_data):
    with urllib.request.urlopen(source_data["html_source"]) as response:
        html_body = response.read()

    doc = lxml_html.fromstring(html_body)
    items = []
    build_date = None
    for article in doc.cssselect("article"):
        heading = article.cssselect("h3")[0]
        link = heading.getparent().get("href")
        full_link = "https://magic.wizards.com" + link

        with urllib.request.urlopen(full_link) as response:
            article_html = response.read()
        article_doc = lxml_html.fromstring(article_html)
        pub_date = article_doc.cssselect("time")[0].text_content()

        items.append({
            "title": heading.text_content(),
            "link": full_link,
            "description": article.cssselect("p")[0].text_content(),
            "guid": full_link,
            "pub_date": pub_date
        })
        if build_date is None:
            build_date = pub_date

    return {
        "title": source_data["site_title"],
        "description": source_data["site_description"],
        "link": source_data["site_link"],
        "last_build_date": build_date,
        "output_file": source_data["output_file"],
        "items": items
    }

def fetch_mtgo_data():
    with urllib.request.urlopen(mtgo_data["html_source"]) as response:
        html_body = response.read().decode("utf-8")

    # The archive page renders its article list in JavaScript from an embedded JSON array
    marker = "window.MTGO.Archive.articles = "
    start = html_body.index(marker) + len(marker)
    articles, _ = json.JSONDecoder().raw_decode(html_body, start)

    items = []
    build_date = None
    for article in articles:
        link = "https://www.mtgo.com/news/" + article["pageName"]
        pub_date = format_datetime(
            datetime.fromtimestamp(int(article["start_date_epoch"]), tz=timezone.utc)
        )
        summary_doc = lxml_html.fragment_fromstring(article["summary"], create_parent="div")

        items.append({
            "title": article["title"].strip(),
            "link": link,
            "description": summary_doc.text_content().strip(),
            "guid": link,
            "pub_date": pub_date
        })
        if build_date is None:
            build_date = pub_date

    return {
        "title": mtgo_data["site_title"],
        "description": mtgo_data["site_description"],
        "link": mtgo_data["site_link"],
        "last_build_date": build_date,
        "output_file": mtgo_data["output_file"],
        "items": items
    }

def generate_rss(data):
    rss = ET.Element("rss", attrib={"version": "2.0", "xmlns:atom": "http://www.w3.org/2005/Atom"})
    channel = ET.SubElement(rss, "channel")
    filename = data["output_file"]

    ET.SubElement(channel, "title").text = data["title"]
    ET.SubElement(channel, "description").text = data["description"]
    ET.SubElement(channel, "link").text = data["link"]
    ET.SubElement(channel, "lastBuildDate").text = data["last_build_date"]

    # Atom self-link (recommended for RSS validity)
    ET.SubElement(channel, "atom:link", {
        "rel": "self",
        "type": "application/rss+xml",
        "href": f"{RSS_SOURCE_LINK}{filename}"
    })

    for entry in data["items"]:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = entry["title"]
        ET.SubElement(item, "description").text = entry["description"]
        ET.SubElement(item, "pubDate").text = entry["pub_date"]
        ET.SubElement(item, "link").text = entry["link"]
        ET.SubElement(item, "guid").text = entry["guid"]
        if {"image_url", "image_size", "image_mimeType"}.issubset(entry):
            ET.SubElement(item, "enclosure", {
                "url": entry["image_url"],
                "length": entry["image_size"],
                "type": entry["image_mimeType"]
            })

    tree = ET.ElementTree(rss)
    ET.indent(tree, space="  ", level=0)
    tree.write(filename, encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    data = fetch_hearthstone_data()
    generate_rss(data)
    data = fetch_magic_story_data(magicstory_data)
    generate_rss(data)
    data = fetch_magic_story_data(magicarchive_data)
    generate_rss(data)
    data = fetch_mtgo_data()
    generate_rss(data)