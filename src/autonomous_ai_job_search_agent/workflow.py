from enum import Enum
class Status(str,Enum):
    DISCOVERED="discovered"; ANALYZED="analyzed"; DRAFTED="drafted"; APPROVED="approved"; SUBMITTED="submitted"; REJECTED="rejected"
_ALLOWED={Status.DISCOVERED:{Status.ANALYZED},Status.ANALYZED:{Status.DRAFTED},Status.DRAFTED:{Status.APPROVED,Status.REJECTED},Status.APPROVED:{Status.SUBMITTED},Status.SUBMITTED:set(),Status.REJECTED:set()}
def transition(current,target,human_approved=False):
    if target not in _ALLOWED[current]: raise ValueError("invalid workflow transition")
    if target in (Status.APPROVED,Status.SUBMITTED) and not human_approved: raise PermissionError("human approval required")
    return target
