import asyncio
from unittest.mock import patch
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app import veo
from app.veo_contract import VeoRequest as R,VeoImage
from app.jobs import Job,JobStore,JobStatus
from app.workspace import workspace_id

def req(**kwargs):return R(request_id='offline-veo-request-v1',prompt='A teapot',**kwargs)

def test_capability_boundaries_and_veo_omni_schema_separation():
    body=veo.build(req(seed=0),'gs://output/clip/')
    assert body['parameters']['seed']==0 and body['parameters']['durationSeconds']==4
    assert 'generation_config' not in body and 'input' not in body
    with pytest.raises(HTTPException):veo.build(req(model='veo-3.1-fast-generate-001',resolution='4k'),'gs://output/')
    with pytest.raises(HTTPException):veo.build(req(model='veo-3.1-lite-generate-001',mode='reference'),'gs://output/')
    with pytest.raises(HTTPException):veo.build(req(mode='reference',duration=4),'gs://output/')

def test_image_ownership_first_last_and_reference_contract():
    handle=workspace_id.set('owner')
    try:
        with patch.object(veo,'gcs_prefix_for_inputs',return_value='gs://input/prefix/'):
            image=VeoImage(uri='gs://input/prefix/workspaces/owner/first.png')
            body=veo.build(req(mode='frames',first_frame=image,last_frame=image),'gs://output/')
            assert body['instances'][0]['lastFrame']['gcsUri']==image.uri
            body=veo.build(req(mode='reference',references=[image],duration=8),'gs://output/')
            assert body['instances'][0]['referenceImages'][0]['referenceType']=='asset'
            with pytest.raises(HTTPException):veo.own_image(VeoImage(uri='gs://input/prefix/workspaces/other/first.png'))
    finally:workspace_id.reset(handle)

def test_extend_does_not_send_generation_duration_or_interaction_id():
    source=Job(id='source',status=JobStatus.completed,video_uri='gs://output/source.mp4',duration_sec=4,meta={'provider':'veo'})
    body=veo.build(req(mode='extend',source_job_id='source'),'gs://output/',source)
    assert 'durationSeconds' not in body['parameters']
    assert body['instances'][0]['video']['mimeType']=='video/mp4'
    assert source.to_dict()['editable'] is False
    source.meta['veo_videos']=[{'gcsUri':'gs://output/first.mp4'},{'gcsUri':'gs://output/second.mp4'}]
    second=veo.build(req(mode='extend',source_job_id='source',source_video_index=1),'gs://output/',source)
    assert second['instances'][0]['video']['gcsUri']=='gs://output/second.mp4'

def test_submission_idempotency_refresh_failure_and_result_recovery():
    async def check():
        store=JobStore();calls=[]
        def cloud(model,action,body):
            calls.append(action)
            if action=='predictLongRunning':return {'name':'projects/offline/operations/1'}
            return {'done':True,'response':{'videos':[{'gcsUri':'gs://output/clip.mp4','mimeType':'video/mp4'}]}}
        handle=workspace_id.set('owner')
        try:
            with patch.object(veo,'job_store',store),patch.object(veo,'cloud',side_effect=cloud),patch.object(veo.settings,'output_gcs_uri','gs://output/'):
                first=await veo.create(req());second=await veo.create(req())
                assert first['id']==second['id'] and calls==['predictLongRunning']
                job=await store.get(first['id'])
                with patch.object(veo,'cloud',side_effect=HTTPException(504,'timeout')):await veo.refresh(job)
                assert job.interaction_id and job.status==JobStatus.generating
                await veo.refresh(job)
                assert job.status==JobStatus.completed and job.video_uri=='gs://output/clip.mp4'
                assert calls.count('predictLongRunning')==1
                other=workspace_id.set('other')
                try:
                    with pytest.raises(HTTPException):await veo.status(first['id'])
                finally:workspace_id.reset(other)
        finally:workspace_id.reset(handle)
    asyncio.run(check())
