from fastapi import APIRouter, Depends

from .security import require_user

router = APIRouter(prefix="/v1/skills", tags=["agent skills"])

SKILLS = [
    {"id":"research","name":"Research assistant","description":"Search and synthesize information from approved sources.","risk":"low","requires_confirmation":False},
    {"id":"coding","name":"Coding workspace","description":"Read and edit files inside an explicitly selected project workspace.","risk":"medium","requires_confirmation":True},
    {"id":"file-organizer","name":"File organizer","description":"Suggest file moves and organization plans; changes require approval.","risk":"medium","requires_confirmation":True},
    {"id":"computer-control","name":"Computer control","description":"Operate an explicitly paired device through an allowlisted action broker.","risk":"high","requires_confirmation":True},
]

@router.get("")
async def list_skills(user=Depends(require_user)):
    return {"skills": SKILLS, "execution_enabled": False,
            "note": "This catalogue is descriptive. No device actions execute until the permission broker is implemented."}
