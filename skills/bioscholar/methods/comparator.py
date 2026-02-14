"""
方法参数提取器
从论文中提取结构化的实验方法参数
"""
import json
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

from ..utils.llm_client import LLMClient, Message
from ..utils.config import METHOD_COMPARATOR_CONFIG

logger = logging.getLogger("bioscholar")

@dataclass
class MethodParameters:
    """方法参数数据结构"""
    category: str  # 方法类别（protein_purification, chromatography等）
    technique: str  # 具体技术（Ni-NTA, 离子交换等）
    parameters: Dict[str, Any]  # 参数键值对
    raw_description: str  # 原始描述
    source: str  # 来源

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)

    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class MethodExtractor:
    """方法参数提取器"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.categories = METHOD_COMPARATOR_CONFIG["extraction_categories"]

    def extract(
        self,
        paper_content: str,
        category: Optional[str] = None,
        focus_sections: Optional[List[str]] = None
    ) -> List[MethodParameters]:
        """
        从论文内容中提取方法参数

        Args:
            paper_content: 论文内容（Methods/Materials部分）
            category: 方法类别，默认从文本中推断
            focus_sections: 关注的具体方法部分

        Returns:
            List[MethodParameters]: 提取的方法参数列表
        """
        logger.info("开始提取方法参数...")

        # 如果没有指定类别，先推断
        if not category:
            category = self._infer_category(paper_content)

        # 构建提取提示词
        extraction_prompt = self._build_extraction_prompt(category, focus_sections)

        try:
            # 使用LLM提取参数
            result = self.llm.extract_structured_data(
                text=paper_content,
                extraction_prompt=extraction_prompt,
                schema={"methods": list, "parameters": dict}
            )

            # 解析结果
            methods = []
            if isinstance(result, dict) and "methods" in result:
                for method_data in result["methods"]:
                    methods.append(MethodParameters(
                        category=category,
                        technique=method_data.get("technique", "Unknown"),
                        parameters=method_data.get("parameters", {}),
                        raw_description=method_data.get("description", ""),
                        source="extraction"
                    ))

            logger.info(f"成功提取 {len(methods)} 个方法")
            return methods

        except Exception as e:
            logger.error(f"参数提取失败: {e}")
            # 返回空结果而不是抛出异常，允许继续处理
            return []

    def _infer_category(self, text: str) -> str:
        """推断方法类别"""
        # 简单的关键词匹配
        category_keywords = {
            "protein_purification": [
                "purification", "纯化", "chromatography", "层析",
                "affinity", "亲和", "Ni-NTA", "His-tag"
            ],
            "crystallization": [
                "crystallization", "结晶", "crystal", "晶体",
                "precipitant", "沉淀剂", "vapor diffusion"
            ],
            "spectroscopy": [
                "spectroscopy", "光谱", "CD", "circular dichroism",
                "fluorescence", "荧光", "NMR"
            ],
        }

        text_lower = text.lower()
        scores = {}

        for category, keywords in category_keywords.items():
            score = sum(1 for kw in keywords if kw.lower() in text_lower)
            scores[category] = score

        # 返回得分最高的类别
        best_category = max(scores, key=scores.get)
        if scores[best_category] > 0:
            return best_category

        # 默认类别
        return METHOD_COMPARATOR_CONFIG["default_category"]

    def _build_extraction_prompt(
        self,
        category: str,
        focus_sections: Optional[List[str]] = None
    ) -> str:
        """构建参数提取提示词"""

        # 获取该类别的参数定义
        param_fields = self.categories.get(category, [])

        prompt = f"""请从以下论文的方法部分（Materials and Methods）中提取实验参数。

**方法类别**: {category}

**任务**:
1. 识别论文中描述的实验技术/方法
2. 提取每个方法的详细参数
3. 以JSON格式返回结果

**需要提取的参数字段**:
{', '.join(param_fields) if param_fields else '提取所有相关参数'}

"""

        if focus_sections:
            prompt += f"\n**重点关注**: {', '.join(focus_sections)}\n"

        prompt += """
**输出格式**:
```json
{
  "methods": [
    {
      "technique": "方法名称（如：Ni-NTA亲和层析）",
      "description": "方法的简要描述",
      "parameters": {
        "参数名": "参数值（带单位，如：50 mM）",
        ...
      }
    }
  ]
}
```

**注意事项**:
- 参数名使用英文标准术语
- 参数值必须包含单位（如果适用）
- 如果某个参数未提及，不要编造
- 数值和单位要准确提取，不要省略
"""

        return prompt

    def extract_specific_technique(
        self,
        paper_content: str,
        technique: str
    ) -> Optional[MethodParameters]:
        """
        提取特定技术的方法参数

        Args:
            paper_content: 论文内容
            technique: 目标技术名称（如：Ni-NTA纯化）

        Returns:
            MethodParameters: 提取的方法参数
        """
        prompt = f"""请从以下论文中提取关于"{technique}"的详细实验参数。

**技术名称**: {technique}

**任务**:
提取该技术的所有相关参数，包括但不限于：
- 缓冲液成分（浓度、pH值）
- 设备参数（流速、温度、体积等）
- 时间、浓度等关键数值
- 任何特殊条件或添加剂

**输出格式**:
```json
{{
  "technique": "{technique}",
  "description": "方法描述",
  "parameters": {{
    "参数英文名": "参数值（带单位）",
    ...
  }}
}}
```

论文内容：
{paper_content}
"""

        try:
            result = self.llm.extract_structured_data(
                text="",  # 内容已在prompt中
                extraction_prompt=prompt,
                schema={"technique": str, "parameters": dict}
            )

            return MethodParameters(
                category="custom",
                technique=result.get("technique", technique),
                parameters=result.get("parameters", {}),
                raw_description=result.get("description", ""),
                source="extraction"
            )

        except Exception as e:
            logger.error(f"提取{technique}参数失败: {e}")
            return None


class MethodComparator:
    """方法比较器 - 核心功能"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.extractor = MethodExtractor(llm_client)

    def compare_methods(
        self,
        papers: List[Dict[str, Any]],
        technique: Optional[str] = None,
        parameters: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        比较多篇论文的方法参数

        Args:
            papers: 论文列表，每个元素包含 {"content": str, "source": str}
            technique: 指定要比较的技术，如果为None则自动匹配
            parameters: 指定要比较的参数列表，如果为None则比较所有参数

        Returns:
            Dict: 比较结果，包含表格、差异分析、建议
        """
        logger.info(f"开始比较 {len(papers)} 篇论文的方法...")

        # 1. 从每篇论文提取方法参数
        all_methods = []
        for paper in papers:
            methods = self.extractor.extract(
                paper_content=paper["content"],
                focus_sections=[technique] if technique else None
            )
            all_methods.extend([{
                "method": m,
                "paper_source": paper.get("source", "unknown")
            } for m in methods])

        if not all_methods:
            return {
                "status": "error",
                "message": "未能从任何论文中提取到方法参数"
            }

        # 2. 如果指定了技术，筛选出相关方法
        if technique:
            all_methods = [
                m for m in all_methods
                if technique.lower() in m["method"].technique.lower()
            ]

        if not all_methods:
            return {
                "status": "error",
                "message": f"未找到关于'{technique}'的方法"
            }

        # 3. 构建比较表格
        comparison = self._build_comparison_table(
            all_methods,
            parameters
        )

        # 4. 分析差异
        analysis = self._analyze_differences(comparison)

        # 5. 生成建议
        suggestions = self._generate_suggestions(comparison, analysis)

        return {
            "status": "success",
            "comparison_table": comparison,
            "analysis": analysis,
            "suggestions": suggestions,
            "methods_count": len(all_methods)
        }

    def _build_comparison_table(
        self,
        methods_data: List[Dict],
        focus_params: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """构建比较表格"""

        # 收集所有参数
        all_params = set()
        for item in methods_data:
            all_params.update(item["method"].parameters.keys())

        # 如果指定了参数，只关注这些
        if focus_params:
            all_params = all_params.intersection(focus_params)

        # 构建表格
        table = {
            "parameters": sorted(list(all_params)),
            "papers": []
        }

        for item in methods_data:
            method = item["method"]
            paper_row = {
                "source": item["paper_source"],
                "technique": method.technique,
                "parameters": {}
            }

            # 填充参数值
            for param in all_params:
                value = method.parameters.get(param, "N/A")
                paper_row["parameters"][param] = value

            table["papers"].append(paper_row)

        return table

    def _analyze_differences(self, comparison: Dict[str, Any]) -> Dict[str, Any]:
        """分析参数差异"""

        parameters = comparison["parameters"]
        papers = comparison["papers"]

        analysis = {
            "significant_differences": [],
            "consistent_parameters": [],
            "unique_parameters": {}
        }

        # 对每个参数分析
        for param in parameters:
            values = []
            for paper in papers:
                value = paper["parameters"].get(param)
                if value != "N/A":
                    values.append(value)

            # 判断是否有显著差异
            if len(values) > 1:
                unique_values = set(values)
                if len(unique_values) > 1:
                    analysis["significant_differences"].append({
                        "parameter": param,
                        "values": list(unique_values),
                        "papers": [p["source"] for p in papers]
                    })
                else:
                    analysis["consistent_parameters"].append(param)

            # 记录每个论文特有的参数
            for paper in papers:
                source = paper["source"]
                if source not in analysis["unique_parameters"]:
                    analysis["unique_parameters"][source] = []

                param_value = paper["parameters"].get(param)
                if param_value != "N/A":
                    # 检查是否其他论文也有
                    other_values = [
                        p["parameters"].get(param)
                        for p in papers
                        if p["source"] != source
                    ]
                    if param_value not in other_values:
                        analysis["unique_parameters"][source].append(param)

        return analysis

    def _generate_suggestions(
        self,
        comparison: Dict[str, Any],
        analysis: Dict[str, Any]
    ) -> List[str]:
        """生成优化建议"""

        suggestions = []

        # 基于差异生成建议
        if analysis["significant_differences"]:
            suggestions.append("发现以下参数存在显著差异：")
            for diff in analysis["significant_differences"][:3]:
                suggestions.append(
                    f"  - {diff['parameter']}: {', '.join(map(str, diff['values']))}"
                )

        # 提示一致的参数可能是标准条件
        if analysis["consistent_parameters"]:
            suggestions.append(
                f"以下参数在所有论文中一致，可能是标准条件：{', '.join(analysis['consistent_parameters'][:5])}"
            )

        return suggestions

    def format_comparison_output(self, result: Dict[str, Any]) -> str:
        """格式化比较结果为可读文本"""

        if result["status"] == "error":
            return f"❌ {result['message']}"

        output = ["# 方法参数比较结果\n"]
        comparison = result["comparison_table"]

        # 1. 生成Markdown表格
        output.append("## 参数对比表\n")

        # 表头
        headers = ["论文", "技术"] + comparison["parameters"]
        output.append("| " + " | ".join(headers) + " |")
        output.append("|" + "|".join(["---"] * len(headers)) + "|")

        # 数据行
        for paper in comparison["papers"]:
            row = [
                paper["source"][:30],  # 限制长度
                paper["technique"][:20]
            ]
            row.extend([
                str(paper["parameters"].get(p, "N/A"))[:15]
                for p in comparison["parameters"]
            ])
            output.append("| " + " | ".join(row) + " |")

        output.append("")

        # 2. 差异分析
        analysis = result["analysis"]
        if analysis["significant_differences"]:
            output.append("## 显著差异参数\n")
            for diff in analysis["significant_differences"]:
                output.append(f"**{diff['parameter']}**")
                output.append(f"  取值: {', '.join(map(str, diff['values']))}\n")

        # 3. 建议
        if result["suggestions"]:
            output.append("## 优化建议\n")
            for suggestion in result["suggestions"]:
                output.append(f"- {suggestion}")

        return "\n".join(output)
