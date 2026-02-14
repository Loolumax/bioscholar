"""
BioScholar 测试脚本
用于验证基础功能
"""
import os
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

# 加载 .env 文件
env_file = Path(__file__).parent / ".env"
if env_file.exists():
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()

from skills.bioscholar.utils.llm_client import LLMClient, Message
from skills.bioscholar.literature.fetcher import LiteratureFetcher
from skills.bioscholar.methods.comparator import MethodExtractor
from skills.bioscholar.router import Router

def test_llm_connection():
    """测试LLM连接"""
    print("\n=== 测试 LLM 连接 ===")

    try:
        client = LLMClient()

        messages = [
            Message(role="system", content="你是一个测试助手。"),
            Message(role="user", content="请回复：LLM连接成功！")
        ]

        response = client.chat(messages, max_tokens=100)
        print(f"✓ LLM响应: {response}")
        return True

    except Exception as e:
        print(f"✗ LLM连接失败: {e}")
        return False


def test_literature_fetch():
    """测试文献获取"""
    print("\n=== 测试文献获取 ===")

    fetcher = LiteratureFetcher()

    # 测试arXiv论文
    test_arxiv = "2301.07041"  # 一个示例arXiv ID
    print(f"尝试获取arXiv论文: {test_arxiv}")

    try:
        paper = fetcher.fetch(test_arxiv)
        print(f"✓ 成功获取论文:")
        print(f"  标题: {paper.title}")
        print(f"  作者: {', '.join(paper.authors[:3])}...")
        print(f"  摘要长度: {len(paper.abstract)} 字符")
        print(f"  内容长度: {len(paper.content)} 字符")
        return True

    except Exception as e:
        print(f"✗ 文献获取失败: {e}")
        return False


def test_method_extraction():
    """测试方法参数提取"""
    print("\n=== 测试方法参数提取 ===")

    # 模拟方法部分文本
    sample_methods = """
Protein Expression and Purification

The His-tagged protein was expressed in E. coli BL21(DE3) cells.
Cells were grown at 37°C in LB medium supplemented with 50 μg/mL kanamycin
until OD600 reached 0.6-0.8. Protein expression was induced with 0.5 mM IPTG
at 18°C for 16 h.

Cells were harvested by centrifugation at 5000 x g for 20 min at 4°C.
The cell pellet was resuspended in lysis buffer (50 mM Tris-HCl pH 8.0,
300 mM NaCl, 20 mM imidazole, 1 mM PMSF) and lysed by sonication.
The lysate was clarified by centrifugation at 15000 x g for 45 min at 4°C.

The supernatant was loaded onto a Ni-NTA agarose column (5 mL column volume)
pre-equilibrated with binding buffer (50 mM Tris-HCl pH 8.0, 300 mM NaCl,
20 mM imidazole). The column was washed with 10 column volumes of binding buffer
containing 40 mM imidazole. The protein was eluted with elution buffer
(50 mM Tris-HCl pH 8.0, 300 mM NaCl, 250 mM imidazole) at a flow rate of
1 mL/min. Fractions containing the protein were pooled and concentrated.
"""

    try:
        llm = LLMClient()
        extractor = MethodExtractor(llm)

        methods = extractor.extract(sample_methods, category="protein_purification")

        print(f"✓ 提取到 {len(methods)} 个方法:")
        for i, method in enumerate(methods, 1):
            print(f"\n  方法 {i}: {method.technique}")
            print(f"    参数数量: {len(method.parameters)}")
            print(f"    主要参数:")
            for key, value in list(method.parameters.items())[:5]:
                print(f"      {key}: {value}")

        return len(methods) > 0

    except Exception as e:
        print(f"✗ 参数提取失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_router():
    """测试路由器"""
    print("\n=== 测试路由器 ===")

    test_cases = [
        {
            "input": "/fetch 2301.07041",
            "expected_intent": "fetch_paper"
        },
        {
            "input": "帮我比较这两篇论文的纯化方法",
            "expected_intent": "compare_methods"
        },
        {
            "input": "这篇论文用了什么缓冲液？",
            "expected_intent": "extract_params"
        }
    ]

    router = Router()

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {test_case['input']}")
        try:
            result = router.route(test_case['input'])
            print(f"  状态: {result['status']}")
            if result['status'] == 'success':
                print(f"  ✓ 路由成功")
            else:
                print(f"  消息: {result.get('message', 'N/A')}")

        except Exception as e:
            print(f"  ✗ 路由失败: {e}")


def main():
    """运行所有测试"""
    print("="*60)
    print("BioScholar 功能测试")
    print("="*60)

    # 检查环境变量
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("\n⚠️  警告: 未设置 ANTHROPIC_API_KEY 环境变量")
        print("请设置API密钥后再运行测试")
        print("\n示例:")
        print("  export ANTHROPIC_API_KEY=your_key_here  # Linux/Mac")
        print("  set ANTHROPIC_API_KEY=your_key_here     # Windows")
        return

    # 运行测试
    results = {
        "LLM连接": test_llm_connection(),
        "文献获取": test_literature_fetch(),
        "参数提取": test_method_extraction(),
    }

    # 总结
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)

    for test_name, passed in results.items():
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"{test_name}: {status}")

    # 测试路由（不需要API，单独运行）
    test_router()

    print("\n" + "="*60)


if __name__ == "__main__":
    main()
