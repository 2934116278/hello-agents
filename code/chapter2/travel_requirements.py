"""第二章练习：不用模型，用规则和一份对话状态收集旅行需求。"""

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


CHAPTER1_SCRIPT = Path(__file__).resolve().parents[1] / "chapter1" / "FirstAgentTest.py"
DESTINATION_PATTERN = re.compile(r"(?:我?(?:想|要|打算|准备)?去|目的地\s*(?:改成|改为|是|[:：]))\s*(\S.*)")
BUDGET_PATTERN = re.compile(r"(?:我的)?预算\s*(?:改成|改为|调整为|是|为|[:：])?\s*(\d{1,9})\s*(?:元|块钱|块)?")
AMOUNT_PATTERN = re.compile(r"(\d{1,9})\s*(?:元|块钱|块)")


@dataclass
class TravelPlan:
    """跨轮保存两项需求，后来的输入可以覆盖旧值。"""

    destination: str | None = None
    budget: int | None = None

    @property
    def ready(self) -> bool:
        return self.destination is not None and self.budget is not None

    def summary(self) -> str:
        return f"{self.destination}，预算 {self.budget} 元"


def collect_reply(plan: TravelPlan, text: str) -> str:
    """像 ELIZA 一样匹配规则；不同的是，这里会更新对话状态。"""
    was_ready = plan.ready
    budget = BUDGET_PATTERN.fullmatch(text) or AMOUNT_PATTERN.fullmatch(text)
    destination = DESTINATION_PATTERN.fullmatch(text)

    if budget:
        plan.budget = int(budget.group(1))
    elif destination:
        plan.destination = destination.group(1).strip()
    elif text.startswith(("预算", "我的预算")):
        return "预算请输入非负整数金额，例如「预算 100 元」。"
    else:
        return "请说「我想去北京」或「预算 100 元」。信息齐了可以输入「开始查询」。"

    if plan.ready:
        status = "已更新" if was_ready else "已确认"
        return f"{status}：{plan.summary()}。"
    if plan.destination is None:
        return f"记下了，预算是 {plan.budget} 元。你想去哪里？"
    return f"记下了，目的地是{plan.destination}。你的预算是多少？"


def handoff(plan: TravelPlan) -> None:
    """把已确认的字段交给第一章脚本，用同一个 Python 环境运行。"""
    if plan.destination is None or plan.budget is None:
        missing = "目的地和预算" if plan.destination is None and plan.budget is None else (
            "目的地" if plan.destination is None else "预算"
        )
        print(f"助手：还缺{missing}，请补充后再开始查询。")
        return

    print(f"助手：正在把需求交给第一章助手：{plan.summary()}。", flush=True)
    result = subprocess.run(
        [sys.executable, str(CHAPTER1_SCRIPT), f"--place={plan.destination}", f"--budget={plan.budget}"],
        check=False,
    )
    if result.returncode != 0:
        print("助手：查询未完成。需求还在，你可以修改后再查询。")


def main() -> None:
    plan = TravelPlan()
    print("助手：请告诉我目的地和预算。可以随时修改，准备好后输入「开始查询」，输入「退出」结束。")
    while True:
        try:
            text = input("你：").strip().rstrip("。！？!?").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text in {"退出", "bye"}:
            break
        if text in {"开始查询", "查询"}:
            handoff(plan)
        else:
            print(f"助手：{collect_reply(plan, text)}")


if __name__ == "__main__":
    main()
