"""Veo jobs reuse the existing durable workspace and media playback routes."""
import asyncio
import hashlib
from fastapi import APIRouter, HTTPException
from app.veo_contract import VeoRequest
from app.config import settings,gcs_prefix_for_inputs
from app.workspace import workspace_id,ConflictError
from app.jobs import job_store,JobStatus,TERMINAL
from app.omni_client import _get_access_token,_requests_session

router=APIRouter(prefix='/api/veo')
admission=asyncio.Lock()
poll_locks={}
MODELS={
    'veo-3.1-generate-001':{'stage':'GA','resolutions':['720p','1080p','4k'],'references':True,'retirement_date':'2027-05-04','retirement_kind':'not_before'},
    'veo-3.1-fast-generate-001':{'stage':'GA','resolutions':['720p','1080p'],'references':True,'retirement_date':'2027-05-04','retirement_kind':'not_before'},
    'veo-3.1-lite-generate-001':{'stage':'Preview','resolutions':['720p','1080p'],'references':False,'retirement_date':None,'retirement_kind':'unannounced'},
}

def cloud(model,action,body):
    url=f'https://us-central1-aiplatform.googleapis.com/v1/projects/{settings.google_cloud_project}/locations/us-central1/publishers/google/models/{model}:{action}'
    try:
        with _requests_session() as session:r=session.post(url,headers={'Authorization':'Bearer '+_get_access_token()},json=body,timeout=180)
    except Exception:raise HTTPException(504,'Veo communication failed; submission may have reached the provider. Check this task before submitting again.') from None
    if not r.ok:
        raise HTTPException(502,f'Veo returned {r.status_code}. Check model access, fixed quota, media and parameters. No automatic generation retry was made.')
    return r.json()

def own_image(image):
    allowed=gcs_prefix_for_inputs().rstrip('/')+f'/workspaces/{workspace_id.get()}/'
    if not image.uri.startswith(allowed):raise HTTPException(403,'Use an image uploaded in this workspace.')
    return {'gcsUri':image.uri,'mimeType':image.mime}

def build(r,output_uri,source=None):
    profile=MODELS[r.model]
    if not r.prompt.strip():raise HTTPException(400,'Enter a video prompt.')
    if r.resolution not in profile['resolutions']:raise HTTPException(400,'This model does not support that resolution.')
    instance={'prompt':r.prompt.strip()}
    params={'storageUri':output_uri,'sampleCount':r.sample_count,'aspectRatio':r.aspect_ratio,
            'resolution':r.resolution,'generateAudio':r.generate_audio}
    if r.negative_prompt:params['negativePrompt']=r.negative_prompt
    if r.seed is not None:params['seed']=r.seed
    if r.mode=='extend':
        if not source or source.status!=JobStatus.completed or source.meta.get('provider')!='veo' or not source.video_uri:raise HTTPException(400,'Choose a completed Veo video from this workspace.')
        videos=source.meta.get('veo_videos') or [{'gcsUri':source.video_uri}]
        if r.source_video_index>=len(videos):raise HTTPException(400,'The selected source video is not available.')
        instance['video']={'gcsUri':videos[r.source_video_index]['gcsUri'],'mimeType':'video/mp4'}
        # Veo determines the 7-second extension; durationSeconds is for generation.
    else:params['durationSeconds']=r.duration
    if r.mode in {'image','frames'}:
        if not r.first_frame:raise HTTPException(400,'Upload the first frame.')
        instance['image']=own_image(r.first_frame)
    elif r.first_frame:raise HTTPException(400,'First frame is only for image or first/last frame mode.')
    if r.mode=='frames':
        if not r.last_frame:raise HTTPException(400,'Upload the last frame.')
        instance['lastFrame']=own_image(r.last_frame)
    elif r.last_frame:raise HTTPException(400,'Last frame is only for first/last frame mode.')
    if r.mode=='reference':
        if not profile['references']:raise HTTPException(400,'Veo Lite does not support asset reference images.')
        if not r.references:raise HTTPException(400,'Upload 1–3 asset reference images.')
        if r.duration!=8:raise HTTPException(400,'Asset reference mode requires 8 seconds.')
        instance['referenceImages']=[{'image':own_image(x),'referenceType':'asset'} for x in r.references]
    elif r.references:raise HTTPException(400,'Use reference mode for asset images.')
    if r.resolution=='4k' and r.duration!=8 and r.mode!='extend':raise HTTPException(400,'Use 8 seconds for 4K generation.')
    return {'instances':[instance],'parameters':params}

async def refresh(job):
    async with poll_locks.setdefault(job.id,asyncio.Lock()):
        await _refresh(job)

async def _refresh(job):
    if not job.interaction_id or job.status==JobStatus.completed:return
    try:
        data=await asyncio.to_thread(cloud,job.request['model'],'fetchPredictOperation',{'operationName':job.interaction_id})
        if not data.get('done'):
            job.touch(JobStatus.generating,'Veo is generating. Refreshing status does not create another video.')
        elif data.get('error'):
            job.error=f"Veo operation failed ({data['error'].get('code','unknown')}).";job.touch(JobStatus.failed,job.error)
        else:
            videos=data.get('response',{}).get('videos',[])
            if not videos:
                job.error='No video returned. The request may have been filtered.';job.touch(JobStatus.failed,job.error)
            else:
                job.video_uri=videos[0]['gcsUri'];job.meta['veo_videos']=videos
                job.meta['playback_ready']=True
                job.touch(JobStatus.completed,'Veo video ready. Saved in this workspace.')
        await job_store.save(job)
    except HTTPException:
        # Keep a known operation recoverable; never resubmit a paid operation.
        job.message='Status temporarily unavailable. Refresh this task to query the same operation.'
        await job_store.save(job)

@router.get('/catalog')
def catalog():return {'models':MODELS,'configured':bool(settings.google_cloud_project and settings.output_gcs_uri),'location':'us-central1'}

@router.post('/preview')
async def preview(r:VeoRequest):
    source=await job_store.get(r.source_job_id) if r.source_job_id else None
    return {'api':'predictLongRunning / us-central1','model':r.model,'request':build(r,'gs://YOUR_OUTPUT/video/',source)}

@router.post('/jobs')
async def create(r:VeoRequest):
    if not settings.output_gcs_uri:raise HTTPException(503,'Configure the existing output storage first.')
    async with admission:
        job_id=hashlib.sha256((workspace_id.get()+':veo:'+r.request_id).encode()).hexdigest()[:32]
        fingerprint=hashlib.sha256(r.model_dump_json(exclude={'request_id'}).encode()).hexdigest()
        existing=await job_store.get(job_id)
        if existing:
            if existing.request_hash!=fingerprint:raise ConflictError('Request identifier already used with different inputs')
            return existing.to_dict()
        if len(await job_store.list())>=settings.max_workspace_jobs:raise HTTPException(429,'Workspace task limit reached.')
        source=await job_store.get(r.source_job_id) if r.source_job_id else None
        out=settings.output_gcs_uri.rstrip('/')+f'/workspaces/{workspace_id.get()}/veo/{job_id}/'
        body=build(r,out,source)
        job=await job_store.create(job_id=job_id,request_hash=fingerprint,request=r.model_dump())
        job.mode='veo';job.source_job_id=r.source_job_id or None
        job.duration_sec=((source.duration_sec or 0)+7) if source and r.mode=='extend' else r.duration
        job.meta.update(provider='veo',model=r.model,veo_mode=r.mode,output_resolution=r.resolution)
        job.touch(JobStatus.submitting,'Submitting one Veo operation…');await job_store.save(job)
        try:
            data=await asyncio.to_thread(cloud,r.model,'predictLongRunning',body)
            if not data.get('name'):raise HTTPException(502,'Veo did not return an operation identifier.')
            job.interaction_id=data['name'];job.touch(JobStatus.generating,'Veo is generating…')
        except Exception:
            job.touch(JobStatus.interrupted,'Submission was interrupted. Verify the provider before creating another task.');await job_store.save(job);raise
        await job_store.save(job)
        return job.to_dict()

@router.get('/jobs')
async def listing():return {'jobs':[j.to_dict() for j in await job_store.list() if j.meta.get('provider')=='veo']}

@router.get('/jobs/{job_id}')
async def status(job_id:str):
    job=await job_store.get(job_id)
    if not job or job.meta.get('provider')!='veo':raise HTTPException(404,'Veo task not found in this workspace.')
    await refresh(job);return job.to_dict()

@router.get('/jobs/{job_id}/video/{index}')
async def video(job_id:str,index:int,download:bool=False):
    from fastapi.responses import RedirectResponse
    from app.gcs_util import sign_gcs_read_url
    job=await job_store.get(job_id)
    items=job.meta.get('veo_videos',[]) if job else []
    if not 0<=index<len(items):raise HTTPException(404,'Veo video not found.')
    url=await asyncio.to_thread(sign_gcs_read_url,items[index]['gcsUri'],download=f'veo-{job_id}-{index+1}.mp4' if download else None)
    return RedirectResponse(url,status_code=302)

@router.get('/submissions/{request_id}')
async def submission(request_id:str):
    import re
    if not re.fullmatch('[A-Za-z0-9_-]{16,80}',request_id):raise HTTPException(400,'Invalid submission identifier.')
    job_id=hashlib.sha256((workspace_id.get()+':veo:'+request_id).encode()).hexdigest()[:32]
    job=await job_store.get(job_id)
    if not job or job.meta.get('provider')!='veo':raise HTTPException(404,'No task found for this submission. Verify the provider before retrying.')
    return job.to_dict()
