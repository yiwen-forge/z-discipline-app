# 开发与验收证据包

本目录用于回应评审对项目真实性、开发过程和定制化依据的追问。文档内容以仓库中的实际代码、测试结果和 Git 记录为准，不把验收测试账号描述成真实用户，也不使用模拟流量冒充真实运营数据。

## 文档目录

| 文档 | 用途 |
|---|---|
| [01-需求规格与功能设计.md](01-需求规格与功能设计.md) | 需求、角色、功能边界、技术架构、数据模型和接口设计 |
| [02-开发日志与版本记录.md](02-开发日志与版本记录.md) | Git 历史、阶段工作和本次迭代记录 |
| [03-测试与部署记录.md](03-测试与部署记录.md) | 自动化测试、浏览器回归、运行验证和部署记录 |
| [04-验收测试数据说明.md](04-验收测试数据说明.md) | 多角色验收账号、覆盖场景和数据边界 |

## 开发佐证

- 代码截图：`docs/evidence/code/`
- 代码截图索引：`docs/evidence/code/manifest.json`
- 版本、测试和部署截图：`docs/evidence/operations/`
- 版本、测试和部署截图索引：`docs/evidence/operations/manifest.json`
- 集成测试：`tests/test_integration.py`
- 浏览器回归：`tests/browser_smoke.py`
- 验收数据脚本：`scripts/seed_acceptance_data.py`
- 代码截图脚本：`scripts/capture_code_evidence.py`
- 运行证据截图脚本：`scripts/capture_operations_evidence.py`

## 数据真实性原则

1. 运营后台的流量图表只统计用户端真实页面访问，不提供模拟流量开关。
2. 验收测试账号统一使用 `acceptance01` 至 `acceptance06` 命名，并在文档中明确标注为测试数据。
3. 线上部署状态只引用仓库中可核验的提交和配置；未实际发布的新版本不会写成“已上线”。
4. 后续若补充特定文旅项目的定制说明，必须基于真实项目名称、业务角色和功能映射填写。

## 重新生成证据

```bash
python -m unittest tests.test_integration -v
python -m tests.browser_smoke
python -m scripts.capture_code_evidence
python -m scripts.capture_operations_evidence
```

运行验收数据脚本前，服务必须已启动：

```bash
python -m scripts.seed_acceptance_data --base-url http://127.0.0.1:8000
```
