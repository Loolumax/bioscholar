# BioScholar - 快速开始指南

## 5分钟快速上手

### 步骤1: 安装依赖

```bash
cd C:/home/zjk/Documents/trae_projects/trae
pip install -r requirements.txt
```

### 步骤2: 配置API密钥

#### Windows (PowerShell):
```powershell
$env:ANTHROPIC_API_KEY="your_api_key_here"
```

#### Windows (CMD):
```cmd
set ANTHROPIC_API_KEY=your_api_key_here
```

#### Linux/Mac:
```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

### 步骤3: 测试功能

```bash
python test_bioscholar.py
```

应该看到：
- ✓ LLM连接成功
- ✓ 文献获取成功
- ✓ 参数提取成功

### 步骤4: 开始使用

#### 交互模式：
```bash
python main.py
```

#### 直接测试方法比较：
```bash
python main.py "/compare-methods https://arxiv.org/abs/2301.07041"
```

---

## 常见使用场景

### 场景1: 比较两篇论文的蛋白纯化方法

```bash
# 假设你下载了paper1.pdf和paper2.pdf到data/papers/
python main.py "/compare-methods data/papers/paper1.pdf data/papers/paper2.pdf"
```

### 场景2: 从arXiv获取并比较

```bash
python main.py "/compare-methods 2301.07041 2301.07042"
```

### 场景3: 提取单篇论文的参数

```bash
python main.py "/extract-params data/papers/paper1.pdf"
```

### 场景4: 自然语言查询

```bash
python main.py "这篇论文的Ni-NTA纯化用了多少咪唑浓度？"
```

---

## 输出示例

### 方法参数对比表：
```markdown
## 参数对比表

| 论文 | 技术 | Tris(mM) | pH | NaCl(mM) | 咪唑(mM) | 流速 |
|------|------|----------|-----|----------|----------|------|
| paper1.pdf | Ni-NTA | 50 | 8.0 | 300 | 250 | 1 mL/min |
| paper2.pdf | Ni-NTA | 50 | 7.5 | 500 | 500 | 2 mL/min |
```

### 差异分析：
- **显著差异参数**:
  - pH: 8.0 vs 7.5
  - NaCl: 300 mM vs 500 mM
  - 咪唑: 250 mM vs 500 mM

### 优化建议：
- pH和盐浓度的差异可能影响蛋白结合效率
- 建议测试不同组合...

---

## 下一步

1. **收集论文**: 将PDF文件放到 `data/papers/` 目录
2. **提取参数**: 使用 `/extract-params` 提取每篇论文的方法
3. **批量比较**: 使用 `/compare-methods` 对比所有论文
4. **知识积累**: 保存有效的参数组合到 `data/methods/`

---

## 获取帮助

在交互模式中输入 `/help` 或查看 `README.md`
