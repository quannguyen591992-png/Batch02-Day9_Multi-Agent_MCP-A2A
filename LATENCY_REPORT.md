# Báo Cáo Độ Trễ Stage 5

## Câu Hỏi Kiểm Thử

> Nếu một công ty vi phạm hợp đồng và trốn thuế, công ty sẽ phải chịu những hậu quả pháp lý và quản lý nào?

## Kết Quả Đo

| Cấu hình | Tổng độ trễ |
|---|---:|
| Cấu hình gốc: `gemini-2.5-flash`, `LAW_ROUTING_MODE=llm` | 56,59 giây |
| Chỉ dùng keyword routing: `gemini-2.5-flash`, `LAW_ROUTING_MODE=keyword` | 36,98 giây |

So với cấu hình gốc, cấu hình tối ưu đã giảm độ trễ 19,61 giây, tương đương khoảng 34,65%.

## Phương Án Tối Ưu Đã Áp Dụng

1. Thay lời gọi LLM dùng để phân luồng của Law Agent bằng cơ chế phân luồng theo từ khóa.
2. Sử dụng `gemini-2.5-flash-lite` để các agent phản hồi nhanh hơn.
3. Tắt thinking output của Gemini trong quy trình thực hành này.
4. Tiếp tục gọi Tax Agent và Compliance Agent song song thông qua LangGraph `Send`.

## Kết Luận

Việc chỉ thay LLM routing bằng keyword routing không giúp giảm độ trễ đáng kể,
do phần lớn thời gian xử lý nằm ở các lời gọi LLM tạo nội dung. Kết hợp keyword
routing với model nhẹ hơn vẫn giúp giảm rõ rệt tổng thời gian xử lý, nhưng kết
quả thực tế còn dao động theo mạng và thời điểm gọi Gemini.

Chạy lệnh `python test_client.py` để hệ thống hiển thị giá trị `TOTAL LATENCY`.
