"""
Hindi YouTube Shorts automation MCP.
Tools create Hindi story briefs, inspect channel/videos, upload rendered MP4s.
Video generation is provider-agnostic: connect your chosen AI video API in render_video().
"""
import os, json, tempfile
from pathlib import Path
from datetime import datetime, timezone
from fastmcp import FastMCP
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

mcp = FastMCP("Hindi YouTube Shorts Automation")

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
           "https://www.googleapis.com/auth/youtube.readonly"]

def yt_client():
    """Build YouTube client from OAuth refresh-token environment variables."""
    required = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]
    missing = [x for x in required if not os.getenv(x)]
    if missing:
        raise RuntimeError("Missing OAuth environment variables: " + ", ".join(missing))
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)

@mcp.tool()
def server_status() -> dict:
    """Check MCP service and configured automation settings."""
    return {"status":"ok","project":"Hindi YouTube Shorts Automation",
            "niche":os.getenv("CHANNEL_NICHE","AI Stories"),
            "language":os.getenv("VIDEO_LANGUAGE","Hindi"),
            "daily_target":int(os.getenv("DAILY_SHORTS_TARGET","3")),
            "video_provider_configured":bool(os.getenv("VIDEO_API_KEY"))}

@mcp.tool()
def create_hindi_story_brief(topic: str, duration_seconds: int = 60,
                             moral: str = "positive") -> dict:
    """Create a ready-to-produce Hindi Shorts story outline and scene prompts."""
    if duration_seconds not in (15,30,45,60):
        return {"error":"duration_seconds must be 15, 30, 45, or 60"}
    return {
      "title_ideas":[f"{topic} की अद्भुत कहानी",f"{topic} से मिली सीख"],
      "hook":"पहले 2 सेकंड में एक रहस्य/चौंकाने वाला सवाल दिखाएँ।",
      "story_prompt":f"{topic} पर {duration_seconds} सेकंड की मौलिक, बच्चों के अनुकूल हिंदी कहानी लिखें। अंत में {moral} सीख हो।",
      "scene_prompt_template":"Vertical 9:16, cinematic 3D animation, expressive characters, consistent character design, dramatic lighting, clear action, no text/watermark.",
      "scenes":[
        {"time":"0-3s","purpose":"Hook","prompt":f"{topic} से जुड़ा रहस्यमय cinematic opening shot"},
        {"time":"3-15s","purpose":"Setup","prompt":"मुख्य पात्र और समस्या का परिचय; medium shot, expressive face"},
        {"time":"15-35s","purpose":"Conflict","prompt":"समस्या बढ़ती है; dynamic camera movement और स्पष्ट action"},
        {"time":"35-50s","purpose":"Resolution","prompt":"पात्र समझदारी/दयालुता से समस्या हल करता है; emotional payoff"},
        {"time":"50-60s","purpose":"Moral + CTA","prompt":"सुंदर final shot, कहानी की सीख voiceover में; छोटा subscribe CTA"}
      ],
      "voiceover":"सरल, स्वाभाविक हिंदी; छोटे वाक्य; scene timings के अनुसार narration.",
      "production_note":"यह brief है, rendered video नहीं। Video API जोड़ने पर scenes को render किया जा सकता है."
    }

@mcp.tool()
def create_short_metadata(topic: str, story_summary: str) -> dict:
    """Generate Hindi Shorts title, description, hashtags, and tags."""
    title=f"{topic} की कहानी 😲 | Hindi AI Story #Shorts"[:100]
    desc=f"{story_summary}\n\nऐसी ही मज़ेदार और प्रेरणादायक हिंदी कहानियों के लिए चैनल Subscribe करें!\n\n#Shorts #HindiStory #AIStory"
    return {"title":title,"description":desc,"tags":["Hindi story","AI story","Hindi Shorts","moral story","shorts"]}

@mcp.tool()
def channel_overview() -> dict:
    """Read authenticated YouTube channel details."""
    yt=yt_client()
    data=yt.channels().list(part="snippet,statistics,contentDetails",mine=True).execute()
    if not data.get("items"): return {"error":"No channel returned; verify OAuth account/permissions."}
    c=data["items"][0]
    return {"channel_id":c["id"],"name":c["snippet"]["title"],
            "description":c["snippet"].get("description",""),
            "statistics":c.get("statistics",{}),
            "uploads_playlist":c["contentDetails"]["relatedPlaylists"]["uploads"]}

@mcp.tool()
def recent_uploads(max_results: int = 10) -> list:
    """List recent videos from the authenticated channel."""
    max_results=max(1,min(max_results,50))
    yt=yt_client()
    ch=yt.channels().list(part="contentDetails",mine=True).execute()["items"][0]
    playlist=ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items=yt.playlistItems().list(part="snippet,contentDetails",playlistId=playlist,
                                  maxResults=max_results).execute().get("items",[])
    return [{"video_id":i["contentDetails"]["videoId"],"title":i["snippet"]["title"],
             "published_at":i["snippet"]["publishedAt"],
             "url":"https://youtube.com/watch?v="+i["contentDetails"]["videoId"]} for i in items]

@mcp.tool()
def upload_short(video_path: str, title: str, description: str = "",
                 tags: str = "Hindi story,AI story,Shorts",
                 privacy_status: str = "private") -> dict:
    """Upload an already-rendered MP4 available on server disk. Defaults to private for safety."""
    p=Path(video_path).expanduser().resolve()
    if not p.is_file(): return {"error":f"File not found on server: {p}"}
    if p.suffix.lower()!=".mp4": return {"error":"Only .mp4 files are accepted"}
    if privacy_status not in ("private","unlisted","public"):
        return {"error":"privacy_status must be private, unlisted, or public"}
    yt=yt_client()
    tag_list=[x.strip() for x in tags.split(",") if x.strip()][:500]
    body={"snippet":{"title":title[:100],"description":description,"tags":tag_list,
                     "categoryId":"22"},
          "status":{"privacyStatus":privacy_status,"selfDeclaredMadeForKids":False}}
    response=yt.videos().insert(part="snippet,status",
       body=body,media_body=MediaFileUpload(str(p),mimetype="video/mp4",resumable=True)).execute()
    vid=response["id"]
    return {"uploaded":True,"video_id":vid,"url":f"https://youtube.com/watch?v={vid}",
            "privacy_status":privacy_status}

@mcp.tool()
def set_video_privacy(video_id: str, privacy_status: str) -> dict:
    """Change visibility of one video; use public only after review."""
    if privacy_status not in ("private","unlisted","public"):
        return {"error":"privacy_status must be private, unlisted, or public"}
    yt=yt_client()
    video=yt.videos().list(part="status",id=video_id).execute().get("items",[])
    if not video: return {"error":"Video not found or not owned by this channel"}
    status=video[0]["status"]
    status["privacyStatus"]=privacy_status
    yt.videos().update(part="status",body={"id":video_id,"status":status}).execute()
    return {"video_id":video_id,"privacy_status":privacy_status}

if __name__=="__main__":
    mcp.run(transport="http",host="0.0.0.0",port=int(os.getenv("PORT","8000")))
