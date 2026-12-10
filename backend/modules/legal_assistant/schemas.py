from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=10000)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=40)

    @model_validator(mode="after")
    def validate_conversation(self):
        for index, message in enumerate(self.messages):
            expected_role = "user" if index % 2 == 0 else "assistant"
            if message.role != expected_role or not message.content.strip():
                raise ValueError("消息必须非空，并按 user、assistant 顺序交替")
        if self.messages[-1].role != "user":
            raise ValueError("最后一条消息必须是用户问题")
        return self


class ChatReply(BaseModel):
    reply: str
