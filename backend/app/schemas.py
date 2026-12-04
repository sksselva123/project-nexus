from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str
    name: str = ""
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class TaskCreate(BaseModel):
    goal: str


class CalculatorRequest(BaseModel):
    expression: str


class SummarizeRequest(BaseModel):
    text: str
    max_sentences: int = 3


class CsvAnalyzeRequest(BaseModel):
    # Kept for completeness; actual CSV analysis uses file upload.
    filename: str = ""


class ApprovalRequest(BaseModel):
    action: str = Field(default="approve")  # approve | reject
    reason: str = ""
