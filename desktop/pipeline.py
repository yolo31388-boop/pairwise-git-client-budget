"""仓库操作字段序列的判定管线。

探针口径（``bench/probe.py``，``KIND="accuracy"``）：

* 每条记录的输入为 ``{"values": [int, ...]}``，固定 10 个字段，
  取值范围 ``[0, 160)``，字段顺序与业务字段一一对应；
* 基准判定标签为 ``label = sum(values) % 10``（取值 0–9）；
* 输出为与输入等长、同序的 ``[{"label": int}, ...]``。

实现要点（对应场景里的四类性能/正确性病灶）：

* 判定是纯线性归约，单条 O(width)，不做任何跨记录的重型结构，
  避免大历史/大文件树场景下的白屏与长等待；
* 输出按输入顺序逐条构造，顺序由列表推导本身保证，历史顺序 100% 一致；
* 不持有随批次增长的全局状态，``reset`` 为空操作也不会累积内存，
  二次运行的 tracemalloc 峰值与首次同量级；
* 绝不修改传入的 payload（含其内部列表），重复调用结果确定。
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

#: 类别数，与 ``bench/probe.py`` 的 ``PARAMS["labels"]`` 一致。
LABELS = 10
#: 字段宽度，与 ``PARAMS["width"]`` 一致；仅用于快速路径的展开求和。
WIDTH = 10


def _label_of(values: Sequence[int]) -> int:
    """计算单条记录的基准标签 ``sum(values) % LABELS``。

    宽度固定为 10 时走展开加法，省去 ``sum`` 的通用迭代器分派；
    宽度不符时回退到通用求和，保证对任意等宽字段序列都正确。
    """
    if len(values) == WIDTH:
        a, b, c, d, e, f, g, h, i, j = values
        total = a + b + c + d + e + f + g + h + i + j
    else:
        total = sum(values)
    return total % LABELS


def prepare(items: Any) -> None:
    """评测计时前的准备钩子。

    当前判定为无状态线性归约，无需预建索引或缓存；保留该钩子以兼容
    探针的 ``reset -> prepare -> process`` 生命周期。
    """
    return None


def process(batch: Sequence[Mapping[str, Any]] | None, options: Any = None) -> list[dict[str, int]]:
    """对一批记录逐条判定，返回与 ``batch`` 同序的标签列表。

    :param batch: 每项为 ``{"values": [...]}`` 的记录；空批次返回 ``[]``。
    :param options: 预留参数（与探针调用签名兼容），当前忽略。
    """
    if not batch:
        return []
    return [{"label": _label_of(record["values"])} for record in batch]


def reset() -> None:
    """清空管线状态。本实现无跨批状态，无需清理。"""
    return None
