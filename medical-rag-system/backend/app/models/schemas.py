from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class ToggleOption(BaseModel):
    enabled: bool = True


class ChunkOption(BaseModel):
    size: int = Field(default=800, ge=100, le=5000)
    overlap: int = Field(default=200, ge=0, le=2000)


class VectorOption(ToggleOption):
    embed_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class IndexRequest(BaseModel):
    chunk: ChunkOption = ChunkOption()
    bm25: ToggleOption = ToggleOption()
    vector: VectorOption = VectorOption()


class DocumentCategoryUpdateRequest(BaseModel):
    category: Optional[str] = Field(default=None, max_length=60)


class TopNOption(BaseModel):
    bm25: int = Field(default=50, ge=1, le=200)
    vector: int = Field(default=50, ge=1, le=200)


class FusionOption(BaseModel):
    method: str = "rrf"
    k: int = Field(default=60, ge=1, le=300)


class RerankOption(BaseModel):
    topk: int = Field(default=30, ge=1, le=200)
    topm: int = Field(default=8, ge=1, le=50)


class LLMOption(BaseModel):
    provider: str = "deepseek"
    model: str = "deepseek-chat"
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class ChatCompletionRequest(BaseModel):
    session_id: Optional[str] = None
    kb_id: Optional[str] = None
    request_id: Optional[str] = None
    query: str = Field(min_length=1)
    topn: TopNOption = TopNOption()
    fusion: FusionOption = FusionOption()
    rerank: RerankOption = RerankOption()
    llm: LLMOption = LLMOption()


class ChatSessionCreateRequest(BaseModel):
    kb_id: str = Field(min_length=1)
    title: Optional[str] = None


class ChatSessionUpdateRequest(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None


class ChatSessionMessageRequest(BaseModel):
    request_id: Optional[str] = None
    query: str = Field(min_length=1)
    topn: TopNOption = TopNOption()
    fusion: FusionOption = FusionOption()
    rerank: RerankOption = RerankOption()
    llm: LLMOption = LLMOption()


class CaseProfileLaborPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employment_status: Optional[Literal["dismissed", "resigned", "employed"]] = None
    contract_status: Optional[Literal["unsigned", "signed", "unknown"]] = None
    salary_status: Optional[Literal["owed", "normal", "unknown"]] = None
    dispute_stage: Optional[Literal["negotiation", "complaint", "arbitration", "litigation", "unknown"]] = None


class CaseProfilePatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    matter_type: Optional[Literal["labor", "contract", "loan", "marriage", "tort", "other"]] = None
    incident_time: Optional[str] = None
    incident_region: Optional[str] = None
    user_role: Optional[str] = None
    claim_goal: Optional[str] = None
    facts_summary: Optional[str] = None
    labor: Optional[CaseProfileLaborPatch] = None


class RetrieveDebugRequest(BaseModel):
    kb_id: str = Field(min_length=1)
    query: str = Field(min_length=1)
    topn: TopNOption = TopNOption()
    fusion: FusionOption = FusionOption()
    rerank: RerankOption = RerankOption()


class ExperimentCase(BaseModel):
    case_id: Optional[str] = None
    query: str = Field(min_length=1)
    relevant_chunk_ids: List[str] = Field(default_factory=list)
    relevant_doc_ids: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class ExperimentRunRequest(BaseModel):
    kb_id: str = Field(min_length=1)
    dataset: List[ExperimentCase] = Field(min_length=1)
    dataset_version: Optional[str] = None
    topn: TopNOption = TopNOption()
    fusion: FusionOption = FusionOption()
    rerank: RerankOption = RerankOption()


class AuthRegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=8, max_length=200)
    display_name: Optional[str] = Field(default=None, max_length=100)


class AuthLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)


class KnowledgeBaseCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)


class KnowledgeBaseUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    status: Optional[str] = Field(default=None, max_length=20)


class ApiEnvelope(BaseModel):
    code: int = 0
    message: str = "ok"
    data: Dict[str, Any]
    trace_id: str
