# Hindi YouTube Shorts Automation MCP

## इसमें क्या है
- Hindi AI Story brief + scene prompt generator
- Shorts title/description/tags generator
- YouTube channel overview + recent uploads
- MP4 upload tool (private/unlisted/public)
- Video privacy update tool
- Render deployment config

## Mobile से GitHub + Render deployment
1. ZIP extract करें.
2. GitHub में नया repository `hindi-youtube-automation-mcp` बनाएँ.
3. Extracted files repository के root में upload करें (ZIP को repository में ZIP की तरह न रखें).
4. Render → New → Web Service → GitHub repository select करें.
5. Build: `pip install -r requirements.txt`; Start: `python server.py`.
6. Deploy के बाद MCP endpoint: `https://YOUR-SERVICE.onrender.com/mcp`.

## YouTube OAuth (ज़रूरी)
Google Cloud Console में project बनाकर YouTube Data API v3 enable करें.
OAuth consent screen configure करें और OAuth Client (Desktop/Web) बनाएं.
Refresh token को OAuth flow से generate करें जिन scopes में:
- `https://www.googleapis.com/auth/youtube.upload`
- `https://www.googleapis.com/auth/youtube.readonly`

Render → Environment में `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` set करें.
कभी भी secrets GitHub code में commit न करें.

## Video generation और daily scheduler
यह MCP prompts और upload देता है; AI video render अपने-आप नहीं करता.
AI video provider API (आपके provider के अनुसार) जोड़कर MP4 बनाना होगा.
रोज़ 3 videos बनाने/publish करने के लिए अलग scheduler/workflow (Render Cron Job, n8n, Make आदि) और video generation provider चाहिए.
पहले `upload_short` में `privacy_status="private"` रखकर test करें; review के बाद ही public करें.

## Security
- Server public URL पर auth layer/API key protection लगाएँ; बिना authentication के production tools expose न करें.
- OAuth refresh token को secret environment variable में ही रखें.
- YouTube policies, copyright, synthetic media disclosures और child-directed audience settings का पालन करें.
