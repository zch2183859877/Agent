"""推理 Agent

负责基于检索到的文档进行多轮长链推理，生成结构化的回答。
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from anthropic import AsyncAnthropic
from loguru import logger

from .base import BaseAgent, AgentResponse
from config.settings import llm_config


@dataclass
class ReasoningStep:
    """推理步骤"""
    step_number: int
    thought: str
    evidence: List[str]
    conclusion: str


@dataclass
class ReasoningResult:
    """推理结果"""
    answer: str
    reasoning_steps: List[ReasoningStep]
    confidence: float
    sources: List[str]
    follow_up_questions: List[str]


class ReasoningAgent(BaseAgent):
    """推理 Agent

    职责：
    1. 接收用户问题和检索到的文档
    2. 进行多轮长链推理
    3. 综合多个来源的信息
    4. 生成结构化的回答
    5. 提供置信度评估和后续问题建议
    """

    def __init__(self):
        super().__init__("reasoning_agent")
        self.client = AsyncAnthropic(api_key=llm_config.anthropic_api_key)
        self.model = llm_config.anthropic_model
        self.max_tokens = llm_config.max_tokens

        # 推理提示模板
        self.system_prompt = """你是一个专业的知识问答助手。你的任务是基于提供的文档内容，进行深入的多步推理，生成准确、全面的回答。

## 推理原则

1. **循序渐进**：将复杂问题分解为多个推理步骤
2. **引用证据**：每个推理步骤都需要引用具体的文档内容作为证据
3. **综合分析**：当多个文档提供不同信息时，需要综合分析
4. **承认不确定性**：当证据不足时，明确指出不确定的部分
5. **结构化输出**：使用清晰的结构组织你的回答

## 输出格式

请按以下格式组织你的回答：

### 推理过程
[列出你的推理步骤，每步包含思考、证据和结论]

### 最终回答
[基于推理过程得出的综合回答]

### 置信度
[评估你对回答的置信度，0-100%]

### 后续问题
[建议用户可能想进一步了解的相关问题]
"""

    async def execute(
        self,
        question: str,
        context: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, str]]] = None,
        **kwargs
    ) -> AgentResponse:
        """执行推理任务

        Args:
            question: 用户问题
            context: 检索到的文档上下文
            chat_history: 聊天历史

        Returns:
            推理结果响应
        """
        try:
            self.logger.info(f"开始推理，问题: '{question[:50]}...'")

            # 构建用户消息
            user_message = self._build_user_message(question, context, chat_history)

            # 调用 LLM 进行推理
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.system_prompt,
                messages=[{"role": "user", "content": user_message}]
            )

            # 解析响应
            response_text = response.content[0].text
            reasoning_result = self._parse_response(response_text, context)

            # 计算 token 使用量
            token_usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens + response.usage.output_tokens
            }

            self.logger.info(f"推理完成，置信度: {reasoning_result.confidence:.1%}")

            return self._create_success_response(
                content=reasoning_result.answer,
                metadata={
                    "reasoning_result": {
                        "answer": reasoning_result.answer,
                        "reasoning_steps": [
                            {
                                "step_number": s.step_number,
                                "thought": s.thought,
                                "evidence": s.evidence,
                                "conclusion": s.conclusion
                            }
                            for s in reasoning_result.reasoning_steps
                        ],
                        "confidence": reasoning_result.confidence,
                        "sources": reasoning_result.sources,
                        "follow_up_questions": reasoning_result.follow_up_questions
                    }
                },
                token_usage=token_usage
            )

        except Exception as e:
            self.logger.error(f"推理失败: {e}")
            return self._create_error_response(str(e))

    def _build_user_message(
        self,
        question: str,
        context: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """构建用户消息"""
        parts = []

        # 添加聊天历史
        if chat_history:
            parts.append("## 对话历史")
            for msg in chat_history[-5:]:  # 只保留最近5条
                role = "用户" if msg["role"] == "user" else "助手"
                parts.append(f"{role}: {msg['content']}")
            parts.append("")

        # 添加检索到的文档
        parts.append("## 参考文档")
        for i, doc in enumerate(context, 1):
            title = doc.get("metadata", {}).get("title", f"文档 {i}")
            source = doc.get("metadata", {}).get("source", "未知来源")
            content = doc.get("content", "")

            parts.append(f"### 文档 {i}: {title}")
            parts.append(f"来源: {source}")
            parts.append(f"内容:\n{content}")
            parts.append("")

        # 添加用户问题
        parts.append("## 用户问题")
        parts.append(question)

        # 添加推理指令
        parts.append("")
        parts.append("请基于以上文档进行多步推理，生成详细的回答。")

        return "\n".join(parts)

    def _parse_response(
        self,
        response_text: str,
        context: List[Dict[str, Any]]
    ) -> ReasoningResult:
        """解析 LLM 响应"""
        # 提取各部分内容
        answer = self._extract_section(response_text, "最终回答")
        confidence = self._extract_confidence(response_text)
        follow_up_questions = self._extract_follow_up_questions(response_text)

        # 提取推理步骤
        reasoning_steps = self._extract_reasoning_steps(response_text)

        # 提取来源
        sources = list(set(
            doc.get("metadata", {}).get("source", "未知")
            for doc in context
        ))

        return ReasoningResult(
            answer=answer or response_text,
            reasoning_steps=reasoning_steps,
            confidence=confidence,
            sources=sources,
            follow_up_questions=follow_up_questions
        )

    def _extract_section(self, text: str, section_name: str) -> Optional[str]:
        """提取指定章节内容"""
        try:
            # 查找章节标题
            start_markers = [f"### {section_name}", f"## {section_name}", f"{section_name}"]
            start_idx = -1

            for marker in start_markers:
                idx = text.find(marker)
                if idx != -1:
                    start_idx = idx + len(marker)
                    break

            if start_idx == -1:
                return None

            # 查找下一个章节标题
            end_markers = ["### ", "## "]
            end_idx = len(text)

            for marker in end_markers:
                idx = text.find(marker, start_idx)
                if idx != -1 and idx < end_idx:
                    end_idx = idx

            return text[start_idx:end_idx].strip()
        except Exception:
            return None

    def _extract_confidence(self, text: str) -> float:
        """提取置信度"""
        try:
            import re
            # 查找百分比
            patterns = [
                r'置信度[：:]\s*(\d+(?:\.\d+)?)%',
                r'(\d+(?:\.\d+)?)%',
                r'置信度[：:]\s*(\d+(?:\.\d+)?)'
            ]

            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    value = float(match.group(1))
                    if value > 1:
                        value = value / 100
                    return min(max(value, 0.0), 1.0)

            return 0.7  # 默认置信度
        except Exception:
            return 0.7

    def _extract_follow_up_questions(self, text: str) -> List[str]:
        """提取后续问题"""
        try:
            import re

            questions = []
            # 查找后续问题章节
            section = self._extract_section(text, "后续问题")
            if section:
                # 提取问题列表
                lines = section.split("\n")
                for line in lines:
                    line = line.strip()
                    if line and (line.startswith("-") or line.startswith("*") or line.startswith("•")):
                        question = line.lstrip("-*•").strip()
                        if question:
                            questions.append(question)
                    elif "?" in line or "？" in line:
                        questions.append(line)

            return questions[:3]  # 最多返回3个问题
        except Exception:
            return []

    def _extract_reasoning_steps(self, text: str) -> List[ReasoningStep]:
        """提取推理步骤"""
        try:
            steps = []
            section = self._extract_section(text, "推理过程")

            if section:
                # 简单解析：按数字编号分割
                import re
                step_pattern = r'(?:^|\n)\s*(?:\d+[\.\)、]|步骤\s*\d+)[：:]?\s*(.*?)(?=(?:\n\s*(?:\d+[\.\)、]|步骤\s*\d+))|$)'
                matches = re.findall(step_pattern, section, re.DOTALL)

                for i, match in enumerate(matches, 1):
                    steps.append(ReasoningStep(
                        step_number=i,
                        thought=match.strip(),
                        evidence=[],
                        conclusion=""
                    ))

            return steps
        except Exception:
            return []
