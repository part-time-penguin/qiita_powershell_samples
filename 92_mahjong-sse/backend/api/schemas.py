from pydantic import BaseModel, Field


class ActionRequest(BaseModel):
    action_type: str = Field(
        ...,
        description="直前の SSE 入力要求の種別。select_drop_tile / request_confirm / request_pattern_choice。",
    )
    select_index: int = -1


class ActionResponse(BaseModel):
    ok: bool
