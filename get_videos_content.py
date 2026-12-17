import requests
from dotenv import load_dotenv
import os

load_dotenv()

def get_video_stats(video_id, make_request_func=None):
    video_stats = {
        "viewCount": 0,
        "likeCount": 0,
        "commentCount": 0
    }
    
    url = os.getenv('URL_VIDEOS')
    params = {"part": "statistics", "id": video_id}

    if make_request_func:
        items = make_request_func(url, params)
    else:
        params["key"] = os.getenv("YOUTUBE_API_KEY")
        items = requests.get(url, params).json().get("items", [])

    if not items:
        return video_stats

    stats = items[0].get("statistics", {})

    video_stats["viewCount"] = stats.get("viewCount", "")
    video_stats["likeCount"] = stats.get("likeCount", "")
    video_stats["commentCount"] = stats.get("commentCount", "")

    return video_stats

def get_video_specific_infos(video_id, make_request_func=None):
    video_specific_infos = {
        "channelTitle": "",
        "tags": []
    }

    url = os.getenv('URL_VIDEOS')
    params = {"part": "snippet", "id": video_id}

    if make_request_func:
        items = make_request_func(url, params)
    else:
        params["key"] = os.getenv("YOUTUBE_API_KEY")
        items = requests.get(url, params).json().get("items", [])

    if not items:
        return video_specific_infos

    snippet = items[0].get("snippet", {})

    video_specific_infos["channelTitle"] = snippet.get("channelTitle", "")
    video_specific_infos["tags"] = snippet.get("tags", [])

    return video_specific_infos