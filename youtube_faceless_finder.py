import requests
import csv
import time

API_KEY = "AIzaSyAG1yj57fCJO55eRw691F5fDrYNrnyI5ko"

KEYWORDS = [
    "personal finance tips",
    "weight loss journey",
    "self improvement mindset",
    "true crime story",
    "history facts",
    "relationship advice",
    "parenting tips",
    "health and wellness",
    "anxiety mental health",
    "motivation mindset",
    "cooking recipes easy",
    "travel tips budget",
    "make money online",
    "productivity tips",
    "sleep and stress relief",
    "spirituality explained",
    "workout at home",
    "investment for beginners",
    "language learning tips",
    "life hacks"
]

MAX_SUBSCRIBERS = 300_000
MIN_AVG_VIEWS = 200_000
TARGET_CHANNELS = 100

found_channels = {}  # channel_id -> data


def search_videos(keyword, page_token=None):
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": keyword,
        "type": "video",
        "maxResults": 50,
        "relevanceLanguage": "en",
        "key": API_KEY,
    }
    if page_token:
        params["pageToken"] = page_token
    r = requests.get(url, params=params)
    return r.json()


def get_channel_details(channel_ids):
    url = "https://www.googleapis.com/youtube/v3/channels"
    params = {
        "part": "snippet,statistics",
        "id": ",".join(channel_ids),
        "key": API_KEY,
    }
    r = requests.get(url, params=params)
    return r.json()


def get_channel_videos(channel_id, max_results=30):
    # Get upload playlist
    url = "https://www.googleapis.com/youtube/v3/channels"
    params = {
        "part": "contentDetails",
        "id": channel_id,
        "key": API_KEY,
    }
    r = requests.get(url, params=params).json()
    try:
        playlist_id = r["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    except (KeyError, IndexError):
        return []

    # Get videos from playlist
    url2 = "https://www.googleapis.com/youtube/v3/playlistItems"
    params2 = {
        "part": "contentDetails",
        "playlistId": playlist_id,
        "maxResults": max_results,
        "key": API_KEY,
    }
    r2 = requests.get(url2, params=params2).json()
    video_ids = [item["contentDetails"]["videoId"] for item in r2.get("items", [])]
    return video_ids


def get_video_stats(video_ids):
    if not video_ids:
        return []
    url = "https://www.googleapis.com/youtube/v3/videos"
    params = {
        "part": "statistics",
        "id": ",".join(video_ids),
        "key": API_KEY,
    }
    r = requests.get(url, params=params).json()
    views = []
    for item in r.get("items", []):
        v = int(item["statistics"].get("viewCount", 0))
        views.append(v)
    return views


def is_likely_faceless(description, title):
    """Rough heuristic: no personal pronouns in channel name/desc suggesting personal brand"""
    personal_signals = ["my name is", "i am a", "follow me", "my journey", "my life", "vlog"]
    combined = (title + " " + description).lower()
    for signal in personal_signals:
        if signal in combined:
            return False
    return True


print("🔍 YouTube Faceless Channel Finder başlatıldı...")
print(f"Hedef: {TARGET_CHANNELS} kanal | Max abone: {MAX_SUBSCRIBERS:,} | Min ort. izlenme: {MIN_AVG_VIEWS:,}\n")

for keyword in KEYWORDS:
    if len(found_channels) >= TARGET_CHANNELS:
        break

    print(f"🔎 Keyword: '{keyword}' | Bulunan kanal: {len(found_channels)}/{TARGET_CHANNELS}")

    search_result = search_videos(keyword)
    items = search_result.get("items", [])

    channel_ids = list(set([
        item["snippet"]["channelId"]
        for item in items
        if item["snippet"]["channelId"] not in found_channels
    ]))

    if not channel_ids:
        continue

    # Batch channel details
    details = get_channel_details(channel_ids)

    for ch in details.get("items", []):
        if len(found_channels) >= TARGET_CHANNELS:
            break

        ch_id = ch["id"]
        if ch_id in found_channels:
            continue

        stats = ch.get("statistics", {})
        snippet = ch.get("snippet", {})

        subscriber_count = int(stats.get("subscriberCount", 0))
        video_count = int(stats.get("videoCount", 1))
        title = snippet.get("title", "")
        description = snippet.get("description", "")
        country = snippet.get("country", "")

        # Filter: subscriber count
        if subscriber_count > MAX_SUBSCRIBERS or subscriber_count < 1000:
            continue

        # Get recent video views
        video_ids = get_channel_videos(ch_id, max_results=20)
        time.sleep(0.2)

        if not video_ids:
            continue

        view_list = get_video_stats(video_ids)
        time.sleep(0.2)

        if not view_list:
            continue

        avg_views = sum(view_list) / len(view_list)

        # Filter: average views
        if avg_views < MIN_AVG_VIEWS:
            continue

        # Faceless heuristic
        if not is_likely_faceless(description, title):
            continue

        found_channels[ch_id] = {
            "Kanal Adı": title,
            "Abone Sayısı": subscriber_count,
            "Toplam Video": video_count,
            "Ort. İzlenme (son 20 video)": int(avg_views),
            "Ülke": country,
            "Niş (Keyword)": keyword,
            "Kanal URL": f"https://www.youtube.com/channel/{ch_id}",
            "Açıklama": description[:200].replace("\n", " "),
        }

        print(f"  ✅ {title} | Abone: {subscriber_count:,} | Ort. İzlenme: {int(avg_views):,}")

    time.sleep(0.5)

# Save to CSV
output_file = "faceless_channels.csv"
fieldnames = ["Kanal Adı", "Abone Sayısı", "Toplam Video", "Ort. İzlenme (son 20 video)",
              "Ülke", "Niş (Keyword)", "Kanal URL", "Açıklama"]

with open(output_file, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(found_channels.values())

print(f"\n✅ Tamamlandı! {len(found_channels)} kanal bulundu.")
print(f"📁 Dosya kaydedildi: {output_file}")
