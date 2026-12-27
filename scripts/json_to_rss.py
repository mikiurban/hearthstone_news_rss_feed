import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

# Configuration
JSON_SOURCE = "https://hearthstone.blizzard.com/en-us/api/blog/articleList/?page=1&pageSize=24"
OUTPUT_FILE = "feed.xml"
RSS_SOURCE_LINK = "https://mikiurban.github.io/hearthstone_news_rss_feed/"
SITE_TITLE = "PlayHearthstone.com News"
SITE_LINK = "https://playhearthstone.com/en-us/news"
SITE_DESCRIPTION = "Fan-curated RSS of official news releases"

def fetch_data():
    if JSON_SOURCE.startswith("http"):
        with urllib.request.urlopen(JSON_SOURCE) as response:
            return json.loads(response.read().decode())
    else:
        with open(JSON_SOURCE, "r", encoding="utf-8") as f:
            return json.load(f)

def generate_rss(data):
    if data:
        build_date = datetime.fromtimestamp(data[0]["publish"] / 1000, tz=timezone.utc)
    else:
        build_date = datetime.now(timezone.utc) - timedelta(days=7)

    rss = ET.Element("rss", attrib={"version": "2.0", "xmlns:atom": "http://www.w3.org/2005/Atom"})
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = SITE_TITLE
    ET.SubElement(channel, "description").text = SITE_DESCRIPTION
    ET.SubElement(channel, "link").text = SITE_LINK
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(build_date)

    # Atom self-link (recommended for RSS validity)
    ET.SubElement(channel, "atom:link", {
        "rel": "self",
        "type": "application/rss+xml",
        "href": f"{RSS_SOURCE_LINK}{OUTPUT_FILE}"
    })

    for entry in data:
        item = ET.SubElement(channel, "item")
        # Map these keys to match your specific JSON structure
        ET.SubElement(item, "title").text = entry.get("title", "No Title")
        ET.SubElement(item, "description").text = entry.get("summary", "")       

        dt = datetime.fromisoformat(entry["publish_details"]["time"].replace("Z", "+00:00"))
        ET.SubElement(item, "pubDate").text = format_datetime(dt)

        ET.SubElement(item, "link").text = entry.get("defaultUrl", SITE_LINK)
        ET.SubElement(item, "guid").text = entry.get("defaultUrl", SITE_LINK)

        image_url = entry["thumbnail"]["url"]
        image_size = str(entry["thumbnail"]["size"])
        image_mimeType = entry["thumbnail"]["mimeType"]
        enclosure = ET.SubElement(item, "enclosure", {
            "url": image_url,
            "length": image_size,
            "type": image_mimeType
        })

    tree = ET.ElementTree(rss)
    ET.indent(tree, space="  ", level=0)
    tree.write(OUTPUT_FILE, encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    data = fetch_data()   
    generate_rss(data)
