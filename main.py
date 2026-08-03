from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import yt_dlp

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExtractResponse(BaseModel):
    success: bool
    title: str = ""
    author: str = ""
    hdNoWatermarkUrl: str = ""
    normalNoWatermarkUrl: str = ""
    duration: int = 0
    errorMessage: str = ""


@app.get("/")
def root():
    return {"status": "Grabtik backend running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/extract")
def extract(url: str):
    if not url or not url.strip():
        raise HTTPException(400, "url parameter required")

    try:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        if not info:
            return ExtractResponse(
                success=False,
                errorMessage="Walang makuha na video info."
            )

        formats = info.get("formats", [])

        combined = [
            f for f in formats
            if f.get("url")
            and (f.get("vcodec") or "none") != "none"
            and (f.get("acookie") or f.get("acodec") or "none") != "none"
        ]

        if not combined:
            combined = [
                f for f in formats
                if f.get("url")
                and (f.get("vcodec") or "none") != "none"
            ]

        combined.sort(key=lambda f: f.get("height") or 0)

        hd_url = combined[-1]["url"] if combined else info.get("url", "")
        normal_url = hd_url
        for f in combined:
            if (f.get("height") or 0) <= 720:
                normal_url = f["url"]

        if not hd_url:
            return ExtractResponse(
                success=False,
                errorMessage="Walang makuha na video URL."
            )

        return ExtractResponse(
            success=True,
            title=info.get("title", "TikTok Video"),
            author=info.get("uploader", info.get("creator", "")),
            hdNoWatermarkUrl=hd_url,
            normalNoWatermarkUrl=normal_url,
            duration=int(info.get("duration") or 0),
        )

    except Exception as e:
        return ExtractResponse(success=False, errorMessage=str(e))
