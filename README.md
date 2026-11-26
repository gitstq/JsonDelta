# JsonDelta 🔀

[![Version](https://img.shields.io/badge/version-1.0.0-blue)](https://github.com/gitstq/JsonDelta/releases)
[![Python](https://img.shields.io/badge/python-3.8%2B-informational)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dependencies](https://img.shields.io/badge/dependencies-0-success)](#-特性)

简体中文 | [繁體中文](README.zh-TW.md) | [English](README.en.md)

**确定性的 JSON 补丁引擎**：实现 RFC 6902（JSON Patch）与 RFC 7386（Merge Patch），
支持从两份文档生成最小补丁、可逆变换、结构化校验与字节级可复现的审计报告。
**零第三方依赖，纯 Python 标准库，全程离线无网络调用。**

## 🎉 介绍

在配置管理、API 契约测试、状态同步与数据迁移中，我们经常需要回答一个问题：
「把 A 变成 B，到底改了哪些地方？」手工 diff 主观、易错，而临时拼出来的脚本
又难以复现。JsonDelta 把这件事变成一个严格、可验证的工程问题：

- **一个标准**：完整实现 RFC 6902 的六种操作（add / remove / replace / move /
  copy / test）与 RFC 7386 合并补丁，遵循 RFC 6901 JSON Pointer 寻址规则；
- **确定性强**：对象键按字典序处理、数组用固定决胜规则的 LCS 对齐，相同输入
  永远产生逐字节相同的补丁，适合提交到代码库做快照测试；
- **可逆可审**：任何补丁都能计算出逆补丁用于回滚，dry-run 能在真正执行前输出
  Markdown / JSON 审计表，让每一次变更都看得见、退得回。

适用场景：配置漂移检测、API 响应契约测试、增量状态同步、补丁回滚、CI 中的
变更门禁与代码评审辅助。

## ✨ 特性

- 🧩 **双标准兼容** —— 同时支持 JSON Patch（RFC 6902）与 Merge Patch（RFC 7386），并可在两者间转换；
- 🔁 **可逆补丁** —— `invert()` 为任意补丁生成逆补丁，应用后精确还原原始文档；
- 🎯 **确定性 diff** —— 排序键 + 固定 LCS 决胜规则，输出逐字节可复现，杜绝随机性；
- 🛡️ **严格校验** —— 校验操作名、成员、指针语法与保留字，变更落地前先拦截错误；
- 📋 **审计友好** —— dry-run 生成稳定的 Markdown / JSON 报告，可直接作为 CI 产物；
- 🪶 **零依赖** —— 仅用 Python 标准库，`pip install` 之外无需任何运行时包；
- 🔒 **完全离线** —— 代码中无任何网络调用，敏感数据永不外传；
- 🧪 **高覆盖自测** —— 79 个单元测试 + 15000 例随机往返模糊测试全部通过。

## 🚀 快速开始

无需安装依赖，Python 3.8+ 即可。直接下载 [`dist/`](dist/) 中的单文件 `pyz`，
或从源码运行：

```bash
git clone https://github.com/gitstq/JsonDelta.git
cd JsonDelta
python3 -m unittest discover -s tests -v   # 自测：79 项全部通过
python3 -m jsondelta --help                 # 查看命令行帮助
```

作为库使用，三行完成「生成 → 应用 → 回滚」闭环：

```python
from jsondelta import diff, apply_patch, invert

source = {"name": "ann", "tags": ["a", "b"]}
target = {"name": "ann", "tags": ["a", "b", "c"], "active": True}

patch = diff(source, target)          # 生成最小补丁
assert apply_patch(source, patch) == target   # 应用后完全等于目标
assert apply_patch(target, invert(source, patch)) == source  # 逆补丁精确还原
```

## 📖 使用指南

### 命令行

所有子命令从文件（或 `-` 表示标准输入）读取 JSON，并输出到标准输出，便于管道组合。

```bash
# 1. 生成补丁：diff <源> <目标>
python3 -m jsondelta diff old.json new.json > patch.json

# 2. 应用补丁：apply <文档> <补丁>
python3 -m jsondelta apply old.json patch.json

# 3. 计算逆补丁
python3 -m jsondelta invert old.json patch.json > undo.json

# 4. 校验补丁结构
python3 -m jsondelta validate patch.json    # 输出 ok

# 5. 干跑审计（执行前预览每一步）
python3 -m jsondelta report old.json patch.json --format md
python3 -m jsondelta report old.json patch.json --format json

# 6. 合并补丁（RFC 7386）
python3 -m jsondelta merge doc.json merge.json
python3 -m jsondelta merge doc.json merge.json --diff   # 转为 JSON Patch

# 7. 解析 JSON Pointer
python3 -m jsondelta pointer doc.json "/a/b/0"
```

### Python API

| 函数 | 作用 |
| --- | --- |
| `diff(source, target)` | 生成把 source 变成 target 的最小 RFC 6902 补丁 |
| `apply_patch(doc, patch)` | 应用补丁；`stop_on_error=False` 可跳过失败操作 |
| `apply_one(doc, op)` | 应用单条操作，输入文档不被修改 |
| `invert(doc, patch)` | 计算逆补丁用于回滚 |
| `validate_patch(patch)` | 结构校验，非法补丁抛 `PatchError` |
| `generate_merge` / `apply_merge` | RFC 7386 合并补丁的生成与应用 |
| `merge_to_patch` | 合并补丁转换为等价的 JSON Patch |
| `report.dry_run` | 逐条模拟操作，返回状态列表 |

> **关于 Merge Patch 的限制**：RFC 7386 规定补丁中的 `null` 表示「删除该成员」，
> 因此无法表达「把某成员设为 null」。遇到此类目标时，`generate_merge()` 会抛出
> `MergePatchError` 并建议使用 `diff()`（RFC 6902 没有此限制）。这是协议层面的约束，
> 而非实现缺陷。

### JSON Pointer

遵循 RFC 6901：`~1` 表示 `/`，`~0` 表示 `~`；空指针 `""` 指向整个文档；
数组索引用十进制数字，`-` 仅用于追加。

## 💡 设计迭代

本项目在自研过程中重点解决了四个工程难题：

1. **确定性**：字典迭代顺序和集合差异运算默认不稳定。实现中对所有键显式排序，
   并为数组 LCS 定义了「相等时优先从源删除」的固定决胜规则，保证补丁可复现。
2. **可逆性**：朴素逆补丁只做操作反转，遇到「移动到已存在的位置」会丢失被覆盖的
   原值。改为在重放时捕获每个操作执行前的状态，按分组生成逆操作序列，覆盖值得以恢复。
3. **协议边界**：RFC 7386 的 `null` 语义与「设为 null」存在根本冲突。选择显式报错
   并引导用户使用 RFC 6902，而不是默默产出错误补丁 —— 宁可拒绝，不可欺骗。
4. **可观测性**：把 dry-run 抽象为独立报告层，输出不含时间戳与主机路径，同一输入
   的报告逐字节一致，可直接纳入版本库与 CI 门禁。

差异化优势：与已有的文本 unified-diff 工具不同，JsonDelta 面向 **JSON 结构化文档**，
理解对象成员与数组语义，提供标准兼容的可逆补丁与协议转换能力。

## 📦 打包部署

使用内置脚本生成可复现的发布产物：

```bash
python3 scripts/build.py
# 产物位于 dist/：
#   jsondelta-1.0.0-py3-none-any.whl   纯 Python wheel
#   jsondelta-1.0.0.pyz                单文件可执行程序
#   jsondelta-1.0.0-src.zip            源码归档
#   SHA256SUMS                         校验和
sha256sum -c dist/SHA256SUMS           # 校验完整性
```

安装与运行：

```bash
pip install dist/jsondelta-1.0.0-py3-none-any.whl
jsondelta --help

# 或使用单文件 pyz（无需安装）
python3 dist/jsondelta-1.0.0.pyz --help
```

## 🤝 贡献

欢迎提交 Issue 与 Pull Request！参与前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。
本项目坚守三条硬指标：**零第三方依赖**、**确定性输出**、**完全离线**。
提交信息遵循 Angular 规范（`feat` / `fix` / `docs` / `refactor` / `test` / `chore`）。

## 📄 协议

本项目基于 [MIT License](LICENSE) 开源，可自由用于商业与私人项目。
