# 贡献指南

感谢关注 JsonDelta！本项目追求三条硬指标，任何改动都不应破坏它们：

1. **零第三方依赖** —— 只使用 Python 标准库。
2. **确定性输出** —— 相同输入必须产生逐字节相同的补丁与报告（无时间戳、
   无主机路径、无集合迭代顺序依赖）。
3. **完全离线** —— 代码中不得出现任何网络调用。

## 开发环境

```bash
git clone https://github.com/gitstq/JsonDelta.git
cd JsonDelta
python3 -m unittest discover -s tests -v
```

无需安装任何依赖；Python 3.8+ 即可。新增功能必须同时补充单元测试。

## 提交规范

遵循 [Angular Commit Message Conventions](https://github.com/angular/angular/blob/main/CONTRIBUTING.md#-commit-message-guidelines)：

```
<type>(<scope>): <subject>

<body>

<footer>
```

常用类型：`feat`（新功能）、`fix`（修复）、`docs`（文档）、`refactor`（重构）、
`test`（测试）、`chore`（构建/杂务）。示例：

```
feat(diff): add stable LCS tie-breaking for array alignment
fix(invert): restore overwritten destination value on move
docs: add trilingual README
```

## 设计约束

- 所有对外 API 必须保持确定性；不要引入 `set` 直接迭代或 `hash()` 参与输出。
- 补丁生成对对象键排序，对数组使用固定决胜规则的 LCS。
- RFC 7386 无法表达「设为 null」时必须抛 `MergePatchError`，不得静默出错。
- 报告输出不得包含时间戳、绝对路径或随机值。

## Pull Request 流程

1. Fork 仓库并创建特性分支；
2. 编写代码 + 测试，确保 `python3 -m unittest discover -s tests` 全绿；
3. 按规范提交，推送后发起 PR；
4. 在 PR 描述中说明动机、设计取舍与兼容性影响。

## 测试

```bash
python3 -m unittest discover -s tests -v      # 完整单元测试
python3 scripts/build.py                       # 构建可复现发布产物
sha256sum -c dist/SHA256SUMS                   # 校验产物完整性
```
