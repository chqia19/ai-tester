# API Test Case Designer v0

这是一个 Python 版 **API Test Case Designer v0** 实现，用于复用 AI Genie 当前已有用户接口完成：

1. 读取用户的 API Integration。
2. 获取原始 OpenAPI spec 和解析后的工具视图。
3. 获取 Integration 凭证信息。
4. 调用 AI Genie 的 `/workflow/node/llm` 生成结构化测试用例设计。
5. 对生成结果做确定性校验。
6. 可选保存到 Canvas 文档。

## 安装

```bash
pip install -e .
```

## 环境变量

```bash
export AI_GENIE_BASE_URL="http://127.0.0.1:8000/api/task-api"
export AI_GENIE_TOKEN="your-user-token"   # 如果后端需要鉴权
```

## CLI 使用

### 列出 Integrations

```bash
api-test-designer list-integrations
```

### 生成测试用例设计

```bash
api-test-designer generate \
  --integration-id order-api \
  --goal "覆盖下单、支付、查询订单的 happy path、鉴权失败、参数校验和边界场景" \
  --model gemini-3-flash-preview \
  --output suite.json
```

### 生成并保存到 Canvas

```bash
api-test-designer generate \
  --integration-id order-api \
  --goal "生成订单 API 的 E2E 测试设计" \
  --save-canvas
```

## Python API

```python
from api_test_designer.client import AiGenieClient
from api_test_designer.designer import ApiTestCaseDesigner

client = AiGenieClient(
    base_url="http://127.0.0.1:8000/api/task-api",
    token="your-user-token",
)

designer = ApiTestCaseDesigner(client)
result = designer.generate_for_integration(
    integration_id="order-api",
    goal="覆盖订单创建、支付、查询和取消流程",
    model="gemini-3-flash-preview",
    save_canvas=True,
)

print(result.suite)
print(result.validation)
```

## v0 边界

- 只生成测试用例设计，不执行真实 API。
- 结构化输出由 LLM 生成，程序负责 schema、endpoint、method、覆盖率等确定性校验。
- 保存能力优先复用 AI Genie Canvas；正式产品化后建议新增专用 `api-test-suites` 模块。