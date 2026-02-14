"""
BioScholar - 主入口
提供便捷的函数接口供Trae调用
"""

import logging
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 加载 .env 文件
env_file = project_root / ".env"
if env_file.exists():
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                import os
                os.environ[key.strip()] = value.strip()

from skills.bioscholar.router import process_user_input, Router
from skills.bioscholar.utils.config import LOGGING_CONFIG

# 配置日志
import logging.config
logging.config.dictConfig(LOGGING_CONFIG)

logger = logging.getLogger("bioscholar")


def main():
    """
    主函数 - 命令行接口
    支持交互式对话和单次命令执行
    """
    import sys

    # 如果提供了命令行参数，执行单次命令
    if len(sys.argv) > 1:
        command = " ".join(sys.argv[1:])
        result = process_user_input(command)
        print(result.get("formatted_output", result.get("response", str(result))))
        return

    # 否则进入交互模式
    print("=" * 60)
    print("BioScholar - 结构生物学/生物信息学AI助手")
    print("=" * 60)
    print("\n可用命令:")
    print("  /compare-methods <论文> [论文2] [论文3]  - 比较方法参数")
    print("  /extract-params <论文>                  - 提取方法参数")
    print("  /fetch <URL/ID>                         - 获取论文")
    print("  /help                                   - 显示帮助")
    print("  /exit                                   - 退出")
    print("\n💡 提示: 直接输入网址即可自动分析文献内容！")
    print("   例如: https://arxiv.org/abs/2301.07041")
    print("-" * 60)

    router = Router()

    while True:
        try:
            user_input = input("\n> ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["/exit", "/quit", "quit", "exit"]:
                print("再见！")
                break

            if user_input.lower() in ["/help", "help"]:
                print_help()
                continue

            # 自动检测URL并分析
            if user_input.startswith("http://") or user_input.startswith("https://"):
                print("\n🔍 检测到网址，正在获取并分析...")
                result = router.route(f"/analyze-url {user_input}")
            else:
                result = router.route(user_input)

            # 显示结果
            if result["status"] == "success":
                if "formatted_output" in result:
                    print("\n" + result["formatted_output"])
                elif "response" in result:
                    print("\n" + result["response"])
                else:
                    print("\n✓ " + str(result))
            else:
                print(f"\n✗ {result.get('message', '处理失败')}")

        except KeyboardInterrupt:
            print("\n\n再见！")
            break
        except Exception as e:
            logger.error(f"处理出错: {e}", exc_info=True)
            print(f"\n✗ 出错了: {e}")


def print_help():
    """打印帮助信息"""
    help_text = """
BioScholar 使用指南
==================

命令式调用:
-----------
/compare-methods <论文来源> [技术名称] [参数列表]
  示例: /compare-methods paper1.pdf paper2.pdf Ni-NTA纯化
        /compare-methods https://arxiv.org/abs/2301.xxxxx

/extract-params <论文来源> [技术名称]
  示例: /extract-params paper1.pdf 蛋白纯化

/fetch <论文来源>
  示例: /fetch 2301.xxxxx
        /fetch https://doi.org/10.xxx

自然语言调用:
-----------
你可以直接描述需求，例如：
  - "帮我比较这几篇论文的蛋白纯化方法参数"
  - "提取paper1.pdf中的结晶条件"
  - "这篇论文用了什么缓冲液？"

支持的输入格式:
---------------
- PDF文件路径: /path/to/paper.pdf
- arXiv ID: 2301.xxxxx
- arXiv URL: https://arxiv.org/abs/2301.xxxxx
- DOI: 10.xxx/xxxx
- 直接URL粘贴

功能说明:
---------
1. 方法参数比较：精确对比不同论文的实验条件
2. 参数提取：从论文中结构化提取实验参数
3. 文献获取：自动下载和解析PDF/网页
4. 差异分析：识别关键参数差异并给出建议
"""
    print(help_text)


# Trae Skill接口
def handle_query(query: str) -> str:
    """
    Trae调用的接口函数

    Args:
        query: 用户查询

    Returns:
        str: 格式化的响应
    """
    result = process_user_input(query)

    if result["status"] == "success":
        if "formatted_output" in result:
            return result["formatted_output"]
        elif "response" in result:
            return result["response"]
        else:
            return str(result)
    else:
        return f"❌ {result.get('message', '处理失败')}"


if __name__ == "__main__":
    main()
