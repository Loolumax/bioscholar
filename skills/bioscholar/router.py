"""
BioScholar 路由器
实现命令式调用和自然语言触发
"""
import re
import logging
from typing import Dict, Any, Optional, List
from enum import Enum

from .literature.fetcher import LiteratureFetcher, PaperContent
from .methods.comparator import MethodComparator
from .utils.llm_client import LLMClient, Message

logger = logging.getLogger("bioscholar")


class IntentType(Enum):
    """意图类型"""
    COMPARE_METHODS = "compare_methods"          # 比较方法
    EXTRACT_PARAMS = "extract_params"            # 提取参数
    FETCH_PAPER = "fetch_paper"                  # 获取论文
    ANALYZE_URL = "analyze_url"                  # 分析URL内容
    SEARCH_KNOWLEDGE = "search_knowledge"        # 搜索知识
    DESIGN_EXPERIMENT = "design_experiment"      # 设计实验
    GENERAL_CHAT = "general_chat"                 # 通用对话


class Router:
    """BioScholar路由器"""

    def __init__(self):
        self.llm = LLMClient()
        self.fetcher = LiteratureFetcher()
        self.comparator = MethodComparator(self.llm)

        # 命令模式映射
        self.command_patterns = {
            r"^/compare-methods": IntentType.COMPARE_METHODS,
            r"^/extract-params": IntentType.EXTRACT_PARAMS,
            r"^/fetch": IntentType.FETCH_PAPER,
            r"^/analyze-url": IntentType.ANALYZE_URL,
            r"^/search": IntentType.SEARCH_KNOWLEDGE,
            r"^/design": IntentType.DESIGN_EXPERIMENT,
        }

        # 自然语言关键词映射
        self.intent_keywords = {
            IntentType.COMPARE_METHODS: [
                "比较", "对比", "compare", "comparison",
                "差异", "difference", "方法参数", "parameters"
            ],
            IntentType.EXTRACT_PARAMS: [
                "提取", "extract", "参数", "parameters",
                "实验条件", "experimental conditions"
            ],
            IntentType.FETCH_PAPER: [
                "获取", "下载", "fetch", "download",
                "论文", "paper", "文献", "article"
            ],
            IntentType.SEARCH_KNOWLEDGE: [
                "搜索", "查找", "search", "find",
                "知识", "knowledge", "相关"
            ],
            IntentType.DESIGN_EXPERIMENT: [
                "设计", "design", "实验方案",
                "优化", "optimize", "建议"
            ],
        }

    def route(self, user_input: str) -> Dict[str, Any]:
        """
        路由用户输入到相应的处理逻辑

        Args:
            user_input: 用户输入（可能是命令或自然语言）

        Returns:
            Dict: 处理结果
        """
        logger.info(f"路由用户输入: {user_input[:100]}...")

        # 1. 检查是否为命令式调用
        command_intent = self._match_command(user_input)
        if command_intent:
            logger.info(f"识别为命令: {command_intent.value}")
            return self._handle_command(user_input, command_intent)

        # 2. 尝试自然语言意图识别
        intent = self._classify_intent(user_input)

        # 3. 提取参数
        params = self._extract_parameters(user_input, intent)

        # 4. 执行相应的操作
        return self._execute_intent(intent, params)

    def _match_command(self, user_input: str) -> Optional[IntentType]:
        """匹配命令模式"""
        user_input = user_input.strip()

        for pattern, intent in self.command_patterns.items():
            if re.match(pattern, user_input, re.IGNORECASE):
                return intent

        return None

    def _classify_intent(self, user_input: str) -> IntentType:
        """
        使用LLM进行意图分类

        Args:
            user_input: 用户输入

        Returns:
            IntentType: 识别的意图
        """
        # 构建分类提示词
        intent_descriptions = "\n".join([
            f"{intent.value}: {', '.join(keywords[:5])}"
            for intent, keywords in self.intent_keywords.items()
        ])

        prompt = f"""你是一个意图分类器。请根据用户输入，将其分类为以下意图之一：

{intent_descriptions}

只返回意图名称，不要其他内容。

用户输入: {user_input}

意图:"""

        try:
            messages = [
                Message(role="system", content="你是BioScholar的意图分类器。"),
                Message(role="user", content=prompt)
            ]

            response = self.llm.chat(messages, temperature=0).strip()

            # 匹配到意图枚举
            for intent in IntentType:
                if intent.value in response.lower():
                    return intent

            # 如果没有匹配，返回默认
            logger.warning(f"无法识别意图: {response}，使用通用对话")
            return IntentType.GENERAL_CHAT

        except Exception as e:
            logger.error(f"意图分类失败: {e}")
            return IntentType.GENERAL_CHAT

    def _extract_parameters(self, user_input: str, intent: IntentType) -> Dict[str, Any]:
        """从用户输入中提取参数"""

        # 对于不同意图，提取不同的参数
        if intent == IntentType.COMPARE_METHODS:
            return self._extract_compare_params(user_input)
        elif intent == IntentType.FETCH_PAPER:
            return self._extract_fetch_params(user_input)
        elif intent == IntentType.EXTRACT_PARAMS:
            return self._extract_extraction_params(user_input)
        else:
            return {"raw_input": user_input}

    def _extract_compare_params(self, user_input: str) -> Dict[str, Any]:
        """提取方法比较的参数"""
        prompt = f"""从以下用户输入中提取信息，以JSON格式返回：

用户输入: {user_input}

请提取：
1. papers: 论文来源列表（文件路径、URL、arXiv ID等）
2. technique: 要比较的技术（如果提及）
3. parameters: 要关注的参数列表（如果提及）

返回格式：
{{
  "papers": ["来源1", "来源2", ...],
  "technique": "技术名称或null",
  "parameters": ["参数1", "参数2", ...] 或 []
}}

只返回JSON，不要其他内容。"""

        try:
            messages = [
                Message(role="system", content="你是信息提取专家。"),
                Message(role="user", content=prompt)
            ]

            response = self.llm.chat(messages, temperature=0)
            import json

            # 清理响应
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()

            params = json.loads(response)
            return params

        except Exception as e:
            logger.error(f"参数提取失败: {e}")
            # 尝试从文本中简单提取
            return {
                "papers": self._extract_paper_references(user_input),
                "technique": None,
                "parameters": []
            }

    def _extract_paper_references(self, text: str) -> List[str]:
        """简单的论文引用提取"""
        # 提取URL、文件路径
        url_pattern = r'https?://[^\s]+'
        urls = re.findall(url_pattern, text)

        # 提取arXiv ID
        arxiv_pattern = r'\d{4}\.\d{4,5}'
        arxiv_ids = re.findall(arxiv_pattern, text)

        # 提取文件路径（简化）
        file_pattern = r'[\w/\\]+\.(?:pdf|PDF)'
        files = re.findall(file_pattern, text)

        return urls + arxiv_ids + files

    def _extract_fetch_params(self, user_input: str) -> Dict[str, Any]:
        """提取文献获取参数"""
        # 提取URL、ID等
        papers = self._extract_paper_references(user_input)

        return {
            "sources": papers if papers else [user_input.strip()]
        }

    def _extract_extraction_params(self, user_input: str) -> Dict[str, Any]:
        """提取参数提取的参数"""
        return self._extract_compare_params(user_input)

    def _handle_command(self, user_input: str, intent: IntentType) -> Dict[str, Any]:
        """处理命令式调用"""

        # 解析命令参数
        parts = user_input.split(None, 1)
        args = parts[1] if len(parts) > 1 else ""

        if intent == IntentType.COMPARE_METHODS:
            params = self._extract_compare_params(args)
        elif intent == IntentType.FETCH_PAPER:
            params = self._extract_fetch_params(args)
        elif intent == IntentType.EXTRACT_PARAMS:
            params = self._extract_extraction_params(args)
        else:
            params = {"raw_input": args}

        return self._execute_intent(intent, params)

    def _execute_intent(self, intent: IntentType, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行意图"""

        try:
            if intent == IntentType.COMPARE_METHODS:
                return self._compare_methods(params)
            elif intent == IntentType.FETCH_PAPER:
                return self._fetch_papers(params)
            elif intent == IntentType.EXTRACT_PARAMS:
                return self._extract_params(params)
            elif intent == IntentType.ANALYZE_URL:
                return self._analyze_url(params)
            elif intent == IntentType.SEARCH_KNOWLEDGE:
                return self._search_knowledge(params)
            elif intent == IntentType.DESIGN_EXPERIMENT:
                return self._design_experiment(params)
            else:
                return self._general_chat(params)

        except Exception as e:
            logger.error(f"执行意图失败 {intent.value}: {e}", exc_info=True)
            return {
                "status": "error",
                "message": f"处理失败: {str(e)}"
            }

    def _compare_methods(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行方法比较"""
        papers_list = params.get("papers", [])
        technique = params.get("technique")
        parameters = params.get("parameters", [])

        if not papers_list:
            return {
                "status": "error",
                "message": "请指定要比较的论文（文件路径、URL或ID）"
            }

        # 获取论文内容
        papers_data = []
        for source in papers_list:
            try:
                paper = self.fetcher.fetch(source)
                papers_data.append({
                    "content": paper.content,
                    "source": paper.title or source
                })
            except Exception as e:
                logger.warning(f"无法获取论文 {source}: {e}")

        if not papers_data:
            return {
                "status": "error",
                "message": "无法获取任何论文内容"
            }

        # 执行比较
        result = self.comparator.compare_methods(
            papers=papers_data,
            technique=technique,
            parameters=parameters if parameters else None
        )

        # 格式化输出
        if result["status"] == "success":
            result["formatted_output"] = self.comparator.format_comparison_output(result)

        return result

    def _fetch_papers(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """获取论文"""
        sources = params.get("sources", [])

        results = []
        for source in sources:
            try:
                paper = self.fetcher.fetch(source)
                results.append({
                    "status": "success",
                    "source": source,
                    "title": paper.title,
                    "authors": paper.authors,
                    "abstract": paper.abstract[:500] + "..." if len(paper.abstract) > 500 else paper.abstract
                })
            except Exception as e:
                results.append({
                    "status": "error",
                    "source": source,
                    "message": str(e)
                })

        return {
            "status": "success",
            "results": results,
            "count": len(results)
        }

    def _extract_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """提取方法参数"""
        # 复用比较方法的逻辑，但只提取不比较
        papers_list = params.get("papers", [])

        if not papers_list:
            return {
                "status": "error",
                "message": "请指定要提取参数的论文"
            }

        # 获取第一篇论文的参数
        source = papers_list[0]
        try:
            paper = self.fetcher.fetch(source)

            # 提取参数
            methods = self.comparator.extractor.extract(paper.content)

            return {
                "status": "success",
                "source": source,
                "methods": [m.to_dict() for m in methods],
                "count": len(methods)
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"提取失败: {str(e)}"
            }

    def _analyze_url(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """分析URL内容"""
        url = params.get("raw_input", "")
        
        if not url:
            return {
                "status": "error",
                "message": "请提供要分析的URL"
            }
        
        try:
            # 获取内容
            paper = self.fetcher.fetch(url)
            
            # 构建分析提示
            analysis_prompt = f"""请分析以下文献内容，提供：

1. **基本信息**
   - 标题
   - 主要作者
   - 研究领域

2. **研究摘要**
   - 研究目的
   - 主要方法
   - 关键发现

3. **实验方法参数**（如果有）
   - 蛋白纯化条件
   - 结晶条件
   - 其他关键参数

4. **研究意义与局限性**

文献标题：{paper.title}
作者：{', '.join(paper.authors[:5]) if paper.authors else '未知'}

摘要：
{paper.abstract[:2000] if paper.abstract else '无摘要'}

正文内容（节选）：
{paper.content[:5000]}
"""
            
            messages = [
                Message(
                    role="system", 
                    content="你是BioScholar，一个专业的结构生物学/生物信息学AI助手。请用中文进行详细分析。"
                ),
                Message(role="user", content=analysis_prompt)
            ]
            
            response = self.llm.chat(messages, max_tokens=4096)
            
            return {
                "status": "success",
                "source": url,
                "title": paper.title,
                "authors": paper.authors,
                "response": response,
                "formatted_output": f"# 📄 文献分析结果\n\n**来源**: {url}\n**标题**: {paper.title}\n\n---\n\n{response}"
            }
            
        except Exception as e:
            logger.error(f"URL分析失败: {e}", exc_info=True)
            return {
                "status": "error",
                "message": f"分析失败: {str(e)}"
            }

    def _search_knowledge(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """搜索知识库"""
        # TODO: 实现向量数据库搜索
        return {
            "status": "pending",
            "message": "知识搜索功能正在开发中"
        }

    def _design_experiment(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """设计实验"""
        # TODO: 实现实验设计
        return {
            "status": "pending",
            "message": "实验设计功能正在开发中"
        }

    def _general_chat(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """通用对话"""
        user_input = params.get("raw_input", "")

        messages = [
            Message(
                role="system",
                content="你是BioScholar，一个专业的结构生物学/生物信息学AI助手。"
            ),
            Message(role="user", content=user_input)
        ]

        response = self.llm.chat(messages)

        return {
            "status": "success",
            "response": response
        }


# 便捷函数
def process_user_input(user_input: str) -> Dict[str, Any]:
    """
    处理用户输入的便捷函数

    Args:
        user_input: 用户输入

    Returns:
        Dict: 处理结果
    """
    router = Router()
    return router.route(user_input)
