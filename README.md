# BioScholar - 结构生物学/生物信息学AI助手

面向结构生物学/生物信息学研究者的AI学习助手，支持**方法参数精确比较**、文献智能解析、实验设计优化等功能。

## ✨ 核心功能

### 🔧 方法参数比较
**精确对比不同论文的实验方法参数**，例如：
- 蛋白纯化缓冲液成分（Tris浓度、pH、NaCl、咪唑浓度）
- 层析条件（流速、柱体积、洗脱体积）
- 结晶筛选条件（蛋白浓度、沉淀剂、pH、温度）

### 📚 文献智能处理
- 支持PDF、arXiv、PubMed Central、普通网页
- 自动提取标题、作者、摘要
- 结构化方法部分解析

### 🎯 双重调用方式
1. **命令式**: `/compare-methods paper1.pdf paper2.pdf`
2. **自然语言**: "帮我比较这几篇论文的纯化参数"

### 📊 混合知识存储
- 方法参数：JSON/CSV表格存储
- 全文知识：向量数据库语义检索

---

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置API密钥

设置环境变量（Anthropic Claude）:
```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

Windows:
```powershell
set ANTHROPIC_API_KEY=your_api_key_here
```

### 3. 运行

#### 交互模式：
```bash
python main.py
```

#### 命令行模式：
```bash
python main.py "/compare-methods paper1.pdf paper2.pdf"
```

---

## 📖 使用指南

### 比较方法参数

```bash
# 命令式
/compare-methods paper1.pdf paper2.pdf Ni-NTA纯化

# 自然语言
帮我比较这两篇论文的蛋白纯化缓冲液参数
```

### 提取实验参数

```bash
/extract-params paper1.pdf 结晶条件
```

### 获取论文

```bash
/fetch 2301.12345
/fetch https://arxiv.org/abs/2301.12345
/fetch https://doi.org/10.1038/s41586
```

---

## 📁 项目结构

```
trae/
├── skills/bioscholar/         # BioScholar Skill
│   ├── router.py              # 路由器（意图识别）
│   ├── literature/            # 文献处理模块
│   │   └── fetcher.py         # 论文获取与解析
│   ├── methods/               # 方法比较模块
│   │   └── comparator.py      # 参数提取与比较
│   └── utils/                 # 工具模块
│       ├── llm_client.py      # LLM API封装
│       └── config.py          # 配置文件
├── knowledge-base/            # 知识库目录
├── data/                     # 数据目录
│   ├── papers/               # 原始PDF
│   └── methods/              # 提取的方法参数
├── main.py                   # 主入口
└── requirements.txt          # 依赖包
```

---

## 🎯 使用示例

### 示例1：比较蛋白纯化参数

```bash
> /compare-methods paper1.pdf paper2.pdf paper3.pdf

# 输出:
# 参数对比表
# | 论文 | 技术 | Tris(mM) | pH | NaCl(mM) | 咪唑(mM) | 流速 | 温度 |
# ...
```

### 示例2：自然语言调用

```bash
> 这几篇论文的结晶条件有什么区别？

# BioScholar自动识别意图，提取结晶条件参数，生成对比表
```

### 示例3：从arXiv获取并比较

```bash
> /compare-methods 2301.12345 2301.67890

# 自动下载论文，提取方法，比较参数
```

---

## 🔧 配置说明

编辑 `skills/bioscholar/utils/config.py`:

```python
# LLM配置
LLM_CONFIG = {
    "provider": "anthropic",  # 或 "openai"
    "model": "claude-sonnet-4-5-20250929",
    "max_tokens": 8192,
    "temperature": 0.3,
}

# 方法比较配置
METHOD_COMPARATOR_CONFIG = {
    "extraction_categories": {
        "protein_purification": [
            "resin_type", "column_volume",
            "buffer_tris_conc", "buffer_ph",
            "nacl_conc", "imidazole_conc",
            ...
        ],
        ...
    }
}
```

---

## 📊 输出格式

方法比较结果包含：

1. **参数对比表**（Markdown格式）
   - 行：每篇论文
   - 列：每个参数

2. **差异分析**
   - 显著差异的参数
   - 一致的参数（可能是标准条件）

3. **优化建议**
   - 基于差异的改进建议
   - 参数选择参考

---

## 🛠️ 开发路线

### ✅ 已完成（v0.1.0）
- [x] 文献获取（PDF/arXiv/网页）
- [x] 方法参数提取
- [x] 多论文参数比较
- [x] 命令式+自然语言调用
- [x] 混合存储架构

### 🚧 开发中（v0.2.0）
- [ ] 向量数据库知识检索
- [ ] 中英双语知识框架
- [ ] 实验设计优化建议
- [ ] 参数可视化图表

### 📋 计划中（v0.3.0）
- [ ] 知识图谱构建
- [ ] 自动文献追踪
- [ ] 多模态输入（图像识别）
- [ ] 与Zotero/Notion集成

---

## 💡 使用技巧

### 1. 参数提取准确性
- 提供完整的方法部分（Materials and Methods）
- 指定具体技术类型（如：Ni-NTA、离子交换）
- 对于PDF，确保文本可提取（非扫描版）

### 2. 比较效果优化
- 限制比较的参数范围（如只比较pH和浓度）
- 选择同类技术的论文（如都是亲和层析）
- 使用论文DOI或arXiv ID确保准确性

### 3. 知识积累
- 定期保存提取的方法参数到 `data/methods/`
- 为常用方法创建模板
- 标注有效的实验条件组合

---

## 🐛 常见问题

**Q: 无法识别PDF内容？**
A: 确保PDF是文本格式，不是扫描图片。可以使用 `pdftotext` 测试。

**Q: 参数提取不准确？**
A: 方法部分的描述越详细越好。可以尝试单独提供方法部分文本。

**Q: arXiv下载失败？**
A: 检查网络连接和arXiv ID格式。某些新论文可能还在处理中。

**Q: API调用超时？**
A: 大文件处理需要更长时间。可以分批处理，或增加 `config.py` 中的超时设置。

---

## 📄 License

MIT

---

## 🤝 贡献

欢迎提交Issue和Pull Request！

---

**作者**: zjk
**版本**: 0.1.0
**日期**: 2026-02-14
