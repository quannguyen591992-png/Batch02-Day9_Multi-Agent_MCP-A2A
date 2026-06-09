# Báo Cáo Bài Lab Day 9: Multi-Agent, MCP Và A2A

## 1. Tổng Quan

Bài lab xây dựng một hệ thống tư vấn pháp lý Multi-Agent theo lộ trình từ gọi
LLM trực tiếp đến hệ thống các agent phân tán giao tiếp bằng A2A Protocol.

Các công việc đã hoàn thành:

- Chuyển LLM provider từ OpenRouter sang Google Gemini.
- Hoàn thành các bài tập được giao trong `CODELAB.md`.
- Chạy và kiểm tra các Stage 1, 2, 3, 4 và Stage 5.
- Đo và tối ưu latency của hệ thống Stage 5.
- Thêm giao diện HTML để chạy và quan sát workflow Stage 5 trực quan.
- Thêm unit test và launcher PowerShell dành cho Windows.

## 2. Kiến Trúc Hệ Thống

Stage 5 gồm 5 service độc lập:

```text
Registry Service     :10000
Customer Agent       :10100
Law Agent            :10101
Tax Agent            :10102
Compliance Agent     :10103
```

Luồng xử lý:

```text
User
  -> Customer Agent
  -> Registry tìm Law Agent
  -> Law Agent phân tích và định tuyến
  -> Tax Agent + Compliance Agent chạy song song
  -> Law Agent tổng hợp
  -> Customer Agent trả kết quả
```

Vai trò từng thành phần:

- **Registry:** lưu thông tin đăng ký và hỗ trợ dynamic discovery.
- **Customer Agent:** điểm vào của người dùng, chuyển câu hỏi pháp lý cho Law Agent.
- **Law Agent:** agent điều phối, phân tích pháp lý và gọi các specialist.
- **Tax Agent:** chuyên xử lý vấn đề thuế.
- **Compliance Agent:** chuyên xử lý tuân thủ và quy định.

## 3. Chuyển Từ OpenRouter Sang Gemini

### Công việc thực hiện

File `common/llm.py` được chuyển từ `ChatOpenAI` qua OpenRouter sang
`ChatGoogleGenerativeAI`.

Cấu hình Gemini được đọc từ biến môi trường:

```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash-lite
REGISTRY_URL=http://localhost:10000
LAW_ROUTING_MODE=keyword
```

Gemini API key thật chỉ được lưu trong `.env`. File này đã nằm trong `.gitignore`
và không được commit vào Git.

### Cấu hình LLM

Các thiết lập chính:

```python
temperature=0.3
thinking_budget=0
output_version="v0"
retries=2
request_timeout=60
```

Ý nghĩa:

- `temperature=0.3`: giúp phản hồi ổn định hơn.
- `thinking_budget=0`: tắt thinking để giảm latency.
- `output_version="v0"`: giữ định dạng nội dung tương thích với code hiện tại.
- `retries=2`: tránh retry quá nhiều khi mạng lỗi.
- `request_timeout=60`: tránh request bị treo quá lâu.

Dependencies được cập nhật trong `pyproject.toml`:

```text
langchain-google-genai
```

## 4. Stage 1: Direct LLM

### Công việc thực hiện

- Chuyển câu hỏi mẫu sang tiếng Việt về luật lao động.
- Sử dụng Gemini thông qua `get_llm()`.
- Áp dụng `temperature=0.3`.

### Mục tiêu đạt được

Chứng minh LLM có thể nhận `SystemMessage`, `HumanMessage` và trả lời trực tiếp,
nhưng chưa có tools, memory hoặc dữ liệu bên ngoài.

### Lệnh chạy

```powershell
$env:PYTHONIOENCODING="utf-8"
python stages\stage_1_direct_llm\main.py
```

## 5. Stage 2 Và Exercise 2: RAG Và Tools

### Công việc thực hiện

- Thêm entry `labor_law` vào knowledge base.
- Tạo tool `check_statute_of_limitations`.
- Hỗ trợ loại vụ án bằng tiếng Anh và tiếng Việt.
- Thêm tool vào danh sách tools.
- Thêm logic thực thi tool call.
- Cải thiện vòng lặp tool calling để hỗ trợ nhiều lượt tool.

Tool trả về thời hiệu:

```text
contract / hợp đồng / vi phạm hợp đồng -> 4 năm
tort / bồi thường ngoài hợp đồng      -> 2-3 năm
property / tài sản                     -> 5 năm
```

### Mục tiêu đạt được

Chứng minh LLM có thể quyết định gọi tool, nhận kết quả tool và tổng hợp câu trả
lời cuối.

### Lệnh chạy

```powershell
python exercises\exercise_2_tools.py
python stages\stage_2_rag_tools\main.py
```

### Kết quả

Exercise 2 đã gọi đúng `check_statute_of_limitations` và trả lời thời hiệu vi
phạm hợp đồng là 4 năm.

## 6. Stage 3: ReAct Agent

### Công việc thực hiện

- Thêm tool `search_case_law`.
- Giữ các tools tìm kiếm luật, tính penalty và kiểm tra compliance.
- Kiểm tra agent tự động thực hiện vòng lặp Think -> Act -> Observe.

### Mục tiêu đạt được

Agent tự quyết định cần gọi những tool nào và có thể gọi nhiều tool trong một
workflow mà không cần viết vòng lặp orchestration thủ công.

### Lệnh chạy

```powershell
python stages\stage_3_single_agent\main.py
```

### Kết quả

Stage 3 đã gọi nhiều tools để phân tích data privacy, thuế và compliance, sau đó
tổng hợp thành câu trả lời cuối.

## 7. Stage 4 Và Exercise 4: Multi-Agent In-Process

### Công việc thực hiện

- Implement `privacy_agent`.
- Thêm keyword routing cho các câu hỏi liên quan:
  - `data`
  - `privacy`
  - `gdpr`
  - `dữ liệu`
- Thêm `privacy_analysis` vào bước tổng hợp.
- Thêm Privacy Agent node và edge vào LangGraph.
- Sửa graph routing để sử dụng conditional edges đúng cách.
- Chuyển các agent trong Exercise 4 sang `async/await`.
- Giữ các specialist chạy song song thông qua LangGraph `Send`.

### Mục tiêu đạt được

Chứng minh hệ thống Multi-Agent có thể mở rộng bằng một specialist mới mà không
phải thay đổi toàn bộ kiến trúc.

### Lệnh chạy

```powershell
python exercises\exercise_4_multiagent.py
python stages\stage_4_milti_agent\main.py
```

### Kết quả

Privacy Agent đã được gọi khi câu hỏi liên quan đến rò rỉ dữ liệu và kết quả
được tổng hợp cùng phân tích pháp lý, thuế và compliance.

## 8. Stage 5: Distributed A2A System

### Cách Hoạt Động

Các agent chạy thành service HTTP độc lập. Mỗi agent:

1. Khởi động service trên port riêng.
2. Tự đăng ký capability và endpoint vào Registry.
3. Cung cấp Agent Card tại `/.well-known/agent.json`.
4. Nhận và trả message theo A2A Protocol.

Customer Agent sử dụng Registry để tìm Law Agent. Law Agent tiếp tục sử dụng
Registry để tìm Tax Agent và Compliance Agent.

Thông tin request được truyền qua các agent:

- `trace_id`: theo dõi toàn bộ request.
- `context_id`: định danh context xử lý.
- `delegation_depth`: ngăn delegation loop vô hạn.

`MAX_DELEGATION_DEPTH = 3` được dùng để giới hạn độ sâu delegation.

### Khởi Động Trên Windows

Đã thêm file `start_all.ps1` để chạy hệ thống trên PowerShell:

```powershell
.\start_all.ps1
```

File này khởi động Registry trước, sau đó lần lượt khởi động specialist,
Law Agent và Customer Agent.

### Kiểm Tra Registry

```powershell
Invoke-RestMethod http://localhost:10000/health

Invoke-RestMethod http://localhost:10000/agents |
    ConvertTo-Json -Depth 5
```

### Kiểm Tra Agent Card

```powershell
Invoke-RestMethod http://localhost:10100/.well-known/agent.json |
    ConvertTo-Json -Depth 5
```

### Chạy Test End-To-End

```powershell
$env:PYTHONIOENCODING="utf-8"
python test_client.py
```

Luồng request end-to-end:

```text
test_client.py
  -> Customer Agent
  -> Registry
  -> Law Agent
  -> Tax Agent + Compliance Agent
  -> Law Agent aggregate
  -> Customer Agent
  -> test_client.py
```

## 9. Fault Tolerance

### Khi Specialist Agent Bị Tắt

Nếu Tax Agent hoặc Compliance Agent bị tắt:

- Law Agent bắt lỗi tại `call_tax` hoặc `call_compliance`.
- Hệ thống vẫn có thể trả về phần phân tích còn lại.
- Câu trả lời bị thiếu specialist tương ứng nhưng toàn hệ thống không crash.

### Khi Agent Chính Bị Tắt

- Tắt Law Agent: Customer Agent không thể delegate câu hỏi pháp lý.
- Tắt Registry: các agent không thể discover lẫn nhau.
- Tắt Customer Agent: người dùng không có entry point để gửi câu hỏi.

### Cách Tắt Tax Agent

```powershell
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
    Where-Object { $_.CommandLine -match "tax_agent" } |
    Select-Object ProcessId, CommandLine

Stop-Process -Id <PID> -Force
```

## 10. Đo Và Tối Ưu Latency

### Cách Đo

`test_client.py` được thêm timer bằng `perf_counter()`:

```python
started_at = perf_counter()
response = await client.send_message(request)
elapsed_seconds = perf_counter() - started_at
```

Kết quả được in ra:

```text
TOTAL LATENCY: ... seconds
```

Latency đo toàn bộ luồng từ lúc client gửi câu hỏi đến khi nhận câu trả lời cuối.

### Phương Án Tối Ưu

#### 1. Keyword Routing Thay Cho LLM Routing

Trước đây Law Agent gọi LLM chỉ để quyết định có cần Tax và Compliance Agent
hay không.

Đã thêm:

```env
LAW_ROUTING_MODE=keyword
```

Với keyword routing, Law Agent kiểm tra các từ như `tax`, `irs`, `sec`, `sox`,
`privacy`, `gdpr` để định tuyến trực tiếp, bỏ được một lượt gọi LLM.

#### 2. Dùng Model Nhẹ Hơn

Model tối ưu:

```env
GEMINI_MODEL=gemini-2.5-flash-lite
```

Model nhẹ giúp các agent phản hồi nhanh hơn.

#### 3. Tắt Gemini Thinking

Trong `common/llm.py`:

```python
thinking_budget=0
```

Thiết lập này giảm thời gian xử lý không cần thiết cho workflow thực hành.

#### 4. Chạy Specialist Song Song

Tax Agent và Compliance Agent tiếp tục chạy song song bằng LangGraph `Send`,
thay vì gọi tuần tự.

### Kết Quả Đo

| Cấu hình | Tổng latency |
|---|---:|
| Cấu hình gốc: `gemini-2.5-flash`, routing bằng LLM | 56,59 giây |
| Cấu hình tối ưu | 36,98 giây |

Kết quả:

```text
56,59 - 36,98 = 19,61 giây
```

So với cấu hình gốc, cấu hình tối ưu giảm khoảng:

```text
19,61 / 56,59 x 100 = 34,65%
```

Chi tiết được ghi trong `LATENCY_REPORT.md`.

## 11. Giao Diện HTML Cho Stage 5

Đã xây dựng Web UI để chạy và quan sát workflow Stage 5 mà không cần sử dụng
terminal.

### Chức Năng

- Nhập câu hỏi pháp lý.
- Hiển thị sơ đồ:

```text
Customer -> Registry -> Law -> Tax + Compliance
```

- Animate agent đang xử lý.
- Hiển thị trạng thái online/offline của từng service.
- Hiển thị Gemini model và routing mode hiện tại.
- Hiển thị câu trả lời cuối.
- Hiển thị trace ID và latency.

### Backend Web

FastAPI cung cấp:

```text
GET  /api/v1/system/status
POST /api/v1/queries
```

Input câu hỏi được validate bằng Pydantic:

```text
Độ dài tối thiểu: 5 ký tự
Độ dài tối đa: 2000 ký tự
```

### Chạy Web UI

Sau khi Stage 5 đã chạy:

```powershell
python -m web_ui
```

Mở:

```text
http://127.0.0.1:8080
```

### Kết Quả Test Web UI

Web UI đã gọi thành công toàn bộ Stage 5 và nhận:

```text
Model: gemini-2.5-flash-lite
Routing: keyword
Latency kiểm thử: 37,16 giây
```

## 12. Kiểm Thử

Đã thêm test cho:

- Gemini configuration.
- Trường hợp thiếu Gemini API key.
- Labor law knowledge entry.
- Tool kiểm tra thời hiệu.
- Privacy Agent routing.
- Privacy graph compilation.
- Keyword routing.
- Web UI HTML.
- Web API validation.
- Web API query response.

Chạy toàn bộ test:

```powershell
python -m pytest -q
```

Kết quả cuối:

```text
9 passed
```

Kiểm tra compile:

```powershell
python -m compileall -q common registry customer_agent law_agent tax_agent compliance_agent stages exercises tests web_ui
```

Kết quả:

```text
compileall: OK
```

## 13. Các File Chính Đã Thay Đổi

### Gemini Và Cấu Hình

- `common/llm.py`
- `.env.example`
- `pyproject.toml`

### Bài Tập

- `exercises/exercise_2_tools.py`
- `exercises/exercise_4_multiagent.py`
- `stages/stage_1_direct_llm/main.py`
- `stages/stage_2_rag_tools/main.py`
- `stages/stage_3_single_agent/main.py`
- `stages/stage_4_milti_agent/main.py`

### Stage 5 Và Latency

- `law_agent/graph.py`
- `tax_agent/graph.py`
- `test_client.py`
- `start_all.ps1`
- `LATENCY_REPORT.md`

### Web UI

- `web_ui/app.py`
- `web_ui/__main__.py`
- `web_ui/static/index.html`

### Tests

- `tests/test_day9.py`
- `tests/test_web_ui.py`

### Tài Liệu

- `README.md`
- `CODELAB.md`
- `QUICK_REFERENCE.md`
- `INSTRUCTOR_GUIDE.md`

## 14. Kết Luận

Bài lab đã hoàn thành toàn bộ các yêu cầu chính:

- Sử dụng Gemini thay cho OpenRouter.
- Hoàn thành tools, RAG, ReAct và Privacy Agent.
- Chạy được hệ thống Multi-Agent phân tán bằng A2A Protocol.
- Kiểm tra dynamic discovery và fault tolerance.
- Đo và giảm latency khoảng 34,65%.
- Cung cấp giao diện HTML trực quan để demo workflow.
- Có unit tests và tài liệu hướng dẫn chạy đầy đủ.

Hệ thống hiện có thể được sử dụng để demo cả kiến trúc, luồng A2A, kết quả phân
tích, latency và khả năng xử lý khi specialist agent bị tắt.
