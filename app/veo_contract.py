"""Veo uses predictLongRunning, separate from Omni Interactions."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class VeoImage(BaseModel):
    model_config = ConfigDict(extra='forbid')
    uri: str = Field(min_length=6,max_length=1500)
    mime: Literal['image/png','image/jpeg'] = 'image/png'

class VeoRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    request_id: str = Field(min_length=16,max_length=80,pattern=r'^[A-Za-z0-9_-]+$')
    model: Literal['veo-3.1-generate-001','veo-3.1-fast-generate-001','veo-3.1-lite-generate-001'] = 'veo-3.1-fast-generate-001'
    mode: Literal['text','image','frames','reference','extend'] = 'text'
    prompt: str = Field(min_length=1,max_length=8000)
    negative_prompt: str = Field(default='',max_length=2000)
    duration: Literal[4,6,8] = 4
    resolution: Literal['720p','1080p','4k'] = '720p'
    aspect_ratio: Literal['16:9','9:16'] = '16:9'
    generate_audio: bool = True
    sample_count: int = Field(default=1,ge=1,le=4)
    seed: int | None = Field(default=None,ge=0,le=4294967295)
    first_frame: VeoImage | None = None
    last_frame: VeoImage | None = None
    references: list[VeoImage] = Field(default_factory=list,max_length=3)
    source_job_id: str = Field(default='',max_length=80)
    source_video_index: int = Field(default=0,ge=0,le=3)
