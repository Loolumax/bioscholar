"""
LLM客户端 - 封装LLM API调用
支持Anthropic Claude和OpenAI GPT
"""
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from .config import LLM_CONFIG

@dataclass
class Message:
    """消息格式"""
    role: str  # "user", "assistant", "system"
    content: str

class LLMClient:
    """LLM API客户端"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化LLM客户端

        Args:
            config: LLM配置，默认使用全局配置
        """
        self.config = config or LLM_CONFIG
        self.provider = self.config["provider"]
        self.model = self.config["model"]

        # 根据provider初始化
        if self.provider == "anthropic":
            try:
                import anthropic
                # 支持自定义base_url（GLM等兼容API）
                client_kwargs = {"api_key": self.config["api_key"]}
                if self.config.get("base_url"):
                    client_kwargs["base_url"] = self.config["base_url"]
                self.client = anthropic.Anthropic(**client_kwargs)
            except ImportError:
                raise ImportError("请安装anthropic库: pip install anthropic")
        elif self.provider == "openai":
            try:
                import openai
                self.client = openai.OpenAI(api_key=self.config["api_key"])
            except ImportError:
                raise ImportError("请安装openai库: pip install openai")
        else:
            raise ValueError(f"不支持的provider: {self.provider}")

    def chat(self, messages: List[Message], **kwargs) -> str:
        """
        发送聊天请求

        Args:
            messages: 消息列表
            **kwargs: 额外参数（temperature, max_tokens等）

        Returns:
            str: 模型响应
        """
        # 合并配置
        params = {
            "model": self.model,
            "temperature": kwargs.get("temperature", self.config.get("temperature", 0.3)),
            "max_tokens": kwargs.get("max_tokens", self.config.get("max_tokens", 4096)),
        }

        # 根据provider调用API
        if self.provider == "anthropic":
            return self._claude_chat(messages, params)
        elif self.provider == "openai":
            return self._gpt_chat(messages, params)

    def _claude_chat(self, messages: List[Message], params: Dict[str, Any]) -> str:
        """Claude API调用"""
        # Claude需要分离system消息
        system_message = ""
        user_messages = []

        for msg in messages:
            if msg.role == "system":
                system_message = msg.content
            else:
                user_messages.append({
                    "role": msg.role,
                    "content": msg.content
                })

        # 调用API
        response = self.client.messages.create(
            system=system_message,
            messages=user_messages,
            **params
        )

        return response.content[0].text

    def _gpt_chat(self, messages: List[Message], params: Dict[str, Any]) -> str:
        """GPT API调用"""
        # 转换消息格式
        api_messages = [{"role": msg.role, "content": msg.content} for msg in messages]

        # 调用API
        response = self.client.chat.completions.create(
            messages=api_messages,
            **params
        )

        return response.choices[0].message.content

    def extract_structured_data(
        self,
        text: str,
        extraction_prompt: str,
        schema: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        从文本中提取结构化数据

        Args:
            text: 输入文本
            extraction_prompt: 提取提示词
            schema: 期望的数据结构（可选，用于验证）

        Returns:
            Dict: 提取的结构化数据
        """
        messages = [
            Message(role="system", content="你是一个专业的数据提取专家。请严格按照要求提取信息，并以JSON格式返回。"),
            Message(role="user", content=f"{extraction_prompt}\n\n文本内容：\n{text}")
        ]

        response = self.chat(messages, temperature=0)  # 低温度保证稳定性

        # 尝试解析JSON
        import json
        try:
            # 清理可能的markdown代码块标记
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()

            data = json.loads(response)

            # 如果提供了schema，验证数据
            if schema:
                self._validate_schema(data, schema)

            return data

        except json.JSONDecodeError as e:
            raise ValueError(f"无法解析LLM返回的JSON: {e}\n原始响应: {response}")

    def _validate_schema(self, data: Dict[str, Any], schema: Dict[str, Any]) -> None:
        """简单schema验证"""
        for key, value_type in schema.items():
            if key not in data:
                raise ValueError(f"缺少必需字段: {key}")
            if not isinstance(data[key], value_type):
                raise ValueError(f"字段 {key} 类型错误: 期望 {value_type}, 实际 {type(data[key])}")