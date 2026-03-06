#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API Client for API Distillation
统一 API 客户端模块
=============================

Features:
- Unified API call interface / 统一 API 调用接口
- Automatic retry with exponential backoff / 自动重试（指数退避）
- Disable reasoning mode support / 支持关闭思考模式
- Batch API call support / 批量 API 调用支持
- Response content extraction with fallback / 响应内容提取（带降级）
- Request logging / 请求日志记录
"""

import time
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)

# 抑制 httpx 的 INFO 级别日志（太吵了）
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


@dataclass
class APIResponse:
    """API Response wrapper / API 响应包装器"""
    content: Optional[str]
    source: str  # 'content', 'reasoning_content', or 'reasoning'
    raw_response: Any
    success: bool
    error: Optional[str] = None


class APIClient:
    """
    Unified API Client with retry logic and content extraction
    统一 API 客户端，含重试逻辑和内容提取
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: int = 180,
        disable_reasoning: bool = True,
        retry_times: int = 3,
        retry_delay: float = 0.1,
    ):
        """
        Initialize API client / 初始化 API 客户端

        Args:
            base_url: API 基础 URL
            api_key: API 密钥
            model: 模型名称
            timeout: 请求超时（秒）
            disable_reasoning: 是否禁用思考模式
            retry_times: 重试次数
            retry_delay: 基础重试延迟（秒）
        """
        self.client = ChatOpenAI(
            temperature=0.0,
            model_name=model,
            base_url=base_url,
            api_key=api_key,
            max_tokens=50,
            extra_body={"enable_thinking": False, "chat_template_kwargs": {"enable_thinking": False}} if disable_reasoning else {},
            request_timeout=timeout,
        )
        self.model = model
        self.disable_reasoning = disable_reasoning
        self.retry_times = retry_times
        self.retry_delay = retry_delay

        logger.info(f"APIClient initialized: model={model}, base_url={base_url}, disable_reasoning={disable_reasoning}")

    def _build_extra_body(self) -> Dict[str, Any]:
        """Build extra_body for API request / 构建 API 请求的 extra_body"""
        if self.disable_reasoning:
            return {
                "enable_thinking": False,
                "chat_template_kwargs": {"enable_thinking": False}
            }
        return {}

    def _extract_content(self, response: Any) -> APIResponse:
        """
        Extract content from API response with fallback
        从 API 响应中提取内容，带降级处理
        
        For ChatOpenAI.invoke() and ChatOpenAI.batch():
        - response is an AIMessage object
        - response.content contains the text
        """
        try:
            content = None
            source = "unknown"

            # ChatOpenAI returns AIMessage directly / ChatOpenAI 直接返回 AIMessage
            if hasattr(response, 'content') and response.content is not None:
                content = response.content.strip()
                source = "content"
                logger.debug("Extracted from AIMessage 'content' field")

            # Fallback to additional_kwargs for some API variants / 回退到 additional_kwargs
            if content is None and hasattr(response, 'additional_kwargs'):
                kwargs = response.additional_kwargs or {}
                if 'reasoning_content' in kwargs:
                    content = kwargs['reasoning_content'].strip()
                    source = "reasoning_content"
                    logger.debug("Extracted from 'reasoning_content' field")
                elif 'reasoning' in kwargs:
                    content = kwargs['reasoning'].strip()
                    source = "reasoning"
                    logger.debug("Extracted from 'reasoning' field")

            return APIResponse(
                content=content,
                source=source,
                raw_response=response,
                success=content is not None and content != "",
                error=None if content else "Empty content in response"
            )

        except Exception as e:
            return APIResponse(
                content=None,
                source="unknown",
                raw_response=None,
                success=False,
                error=f"Content extraction failed: {e}"
            )

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.8,
        max_tokens: int = 500,
        extra_params: Optional[Dict[str, Any]] = None,
    ) -> APIResponse:
        """
        Send chat completion request with retry logic
        发送聊天完成请求，含重试逻辑

        Note: extra_body for disabling thinking is set in __init__, parameters like
        temperature/max_tokens are passed via .bind() to preserve extra_body
        """
        # Use .bind() to override parameters for this call
        # This preserves extra_body set in constructor
        bind_kwargs = {
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        # Merge extra parameters / 合并额外参数
        if extra_params:
            bind_kwargs.update(extra_params)

        client_to_use = self.client.bind(**bind_kwargs)

        # Retry loop / 重试循环
        for attempt in range(self.retry_times):
            try:
                logger.debug(f"Sending request (attempt {attempt + 1}/{self.retry_times})")

                # Use ChatOpenAI.invoke for single request / 使用 invoke 进行单次请求
                response = client_to_use.invoke(messages)

                # Extract content / 提取内容
                result = self._extract_content(response)

                if result.success:
                    return result

                # Retry on empty content / 空内容时重试
                logger.warning(f"Empty content (attempt {attempt + 1}/{self.retry_times})")

            except Exception as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{self.retry_times}): {e}")

            # Exponential backoff before retry / 重试前指数退避
            if attempt < self.retry_times - 1:
                delay = self.retry_delay * (2 ** attempt)
                logger.debug(f"Retrying after {delay}s delay")
                time.sleep(delay)

        # All attempts failed / 所有尝试失败
        return APIResponse(
            content=None,
            source="unknown",
            raw_response=None,
            success=False,
            error=f"All {self.retry_times} attempts failed"
        )

    def chat_simple(
        self,
        prompt: str,
        temperature: float = 0.8,
        max_tokens: int = 500,
    ) -> Optional[str]:
        """
        Simple chat interface - returns content string directly
        简单聊天接口 - 直接返回内容字符串
        """
        messages = [{"role": "user", "content": prompt}]
        result = self.chat(messages, temperature=temperature, max_tokens=max_tokens)
        return result.content if result.success else None

    def batch(
        self,
        prompts: List[str],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> List[Any]:
        """
        Batch chat completion - calls LLM with multiple prompts in batch
        批量聊天完成 - 批量调用 LLM 处理多个提示

        Note: extra_body for disabling thinking is set in __init__, not passed here

        Args:
            prompts: List of prompt strings / 提示字符串列表
            temperature: Temperature for generation (uses default if None) / 生成温度（None 则使用默认值）
            max_tokens: Max tokens for response (uses default if None) / 响应最大 token 数（None 则使用默认值）

        Returns:
            List of response objects / 响应对象列表
        """
        # Build messages list / 构建消息列表
        messages_list = [[{"role": "user", "content": prompt}] for prompt in prompts]

        # Use .bind() to override parameters for this call
        # This is the correct way to pass per-call parameters in langchain
        client_to_use = self.client
        if temperature is not None or max_tokens is not None:
            bind_kwargs = {}
            if temperature is not None:
                bind_kwargs["temperature"] = temperature
            if max_tokens is not None:
                bind_kwargs["max_tokens"] = max_tokens
            client_to_use = self.client.bind(**bind_kwargs)

        # Call batch API / 调用批量 API
        # Note: extra_body is already set in client constructor, don't pass it here
        logger.debug(f"Batch calling with {len(prompts)} prompts")
        responses = client_to_use.batch(messages_list)

        return responses


def create_client_from_config(config_path: str) -> APIClient:
    """
    Create APIClient from configuration file
    从配置文件创建 APIClient

    Args:
        config_path: 配置文件路径（YAML）

    Returns:
        配置好的 APIClient
    """
    import yaml

    with open(config_path, 'r', encoding='utf-8') as f:
        api_config = yaml.safe_load(f)

    api = api_config.get('api', {})
    conc = api_config.get('concurrency', {})

    return APIClient(
        base_url=api.get('base_url', 'http://localhost:8000/v1'),
        api_key=api.get('api_key', 'sk-no-key-needed'),
        model=api.get('model', 'qwen3-235b'),
        timeout=api.get('timeout', 180),
        disable_reasoning=api.get('disable_reasoning', True),
        retry_times=conc.get('retry_times', 3),
        retry_delay=conc.get('retry_delay', 0.1),
    )


def create_client(
    api_config: Dict[str, Any],
    generation_config: Optional[Dict[str, Any]] = None,
    concurrency_config: Optional[Dict[str, Any]] = None,
) -> APIClient:
    """
    Create APIClient from configuration dictionaries
    从配置字典创建 APIClient
    """
    api = api_config.get('api', {})
    gen = generation_config or api_config.get('generation', {})
    conc = concurrency_config or api_config.get('concurrency', {})

    return APIClient(
        base_url=api.get('base_url', 'http://localhost:8000/v1'),
        api_key=api.get('api_key', 'sk-no-key-needed'),
        model=api.get('model', 'qwen3-235b'),
        timeout=api.get('timeout', 180),
        disable_reasoning=gen.get('disable_reasoning', True),
        retry_times=conc.get('retry_times', 3),
        retry_delay=conc.get('retry_delay', 0.1),
    )
