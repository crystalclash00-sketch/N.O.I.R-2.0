"""Authenticated ElevenLabs text-to-speech streaming proxy."""
import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from ..config import get_settings
from ..models import User
from ..routes.users import get_current_user
from ..schemas import VoiceRequest

router = APIRouter(prefix="/api/voice", tags=["voice"])


@router.post("/speech")
async def speech(payload: VoiceRequest, user: User = Depends(get_current_user)):
    settings = get_settings()
    if not settings.elevenlabs_api_key or not settings.elevenlabs_voice_id:
        raise HTTPException(status_code=503, detail="Voice is not configured on the N.O.I.R. server")

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{settings.elevenlabs_voice_id}/stream"
    client = httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=10.0))
    request = client.build_request(
        "POST",
        url,
        headers={
            "xi-api-key": settings.elevenlabs_api_key,
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
        },
        json={
            "text": payload.text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
                "use_speaker_boost": True,
            },
        },
    )
    try:
        response = await client.send(request, stream=True)
    except httpx.TimeoutException:
        await client.aclose()
        raise HTTPException(status_code=504, detail="Voice generation timed out")
    except httpx.RequestError:
        await client.aclose()
        raise HTTPException(status_code=502, detail="Voice service is temporarily unreachable")

    if response.status_code >= 400:
        status_code = response.status_code
        await response.aclose()
        await client.aclose()
        if status_code in {401, 403}:
            raise HTTPException(status_code=503, detail="Voice provider credentials were rejected")
        if status_code == 429:
            raise HTTPException(status_code=429, detail="Voice provider quota or rate limit reached")
        raise HTTPException(status_code=502, detail="Voice generation failed")

    async def audio_chunks():
        try:
            async for chunk in response.aiter_bytes():
                if chunk:
                    yield chunk
        finally:
            await response.aclose()
            await client.aclose()

    return StreamingResponse(
        audio_chunks(),
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
