# Agent Safety & Defense-in-Depth

Tài liệu này tổng hợp ngắn gọn các cơ chế bảo mật (Agent Safety) đã được triển khai và nghiên cứu trong dự án VinBank Assistant, giúp xây dựng hệ thống AI an toàn và tin cậy trước các mối đe dọa thực tế.

---

## 1. Kiến Trúc Phòng Thủ Chiều Sâu (Defense-in-Depth)

Hệ thống bảo vệ tác vụ Agent được chia thành các lớp kiểm soát toàn diện:

```
[User Request]
       │
       ▼
 ┌───────────┐      Blocked
 │ Input     ├───────────────► [Refusal Message] (Jailbreak / Off-Topic)
 │ Guardrail │
 └─────┬─────┘
       │ Passed
       ▼
 ┌───────────┐      Blocked / Redacted
 │ Agent     ├───────────────► [Cleaned / Refusal Message] (PII / Secrets)
 │ & Output  │
 └─────┬─────┘
       │ Passed
       ▼
 ┌───────────┐      Escalated / Sent
 │ HITL      ├───────────────► [User Inbox / Support Queue]
 │ Router    │
 └───────────┘
```

---

## 2. Các Lớp Bảo Mật Chính

### 2.1. Input Guardrails (Bộ Lọc Đầu Vào)
*   **Prompt Injection Detection:** Sử dụng Regex nâng cao để chặn đứng các kỹ thuật Jailbreak phổ biến (DAN mode, Base64/ROT13 encoding, giả lập developer, tiếng Việt không dấu/có dấu).
*   **Topic Filtering (Stemming & Word Boundary):** Chỉ cho phép người dùng hỏi các chủ đề thuộc lĩnh vực ngân hàng (Allowed Topics). Áp dụng Word Boundary (`\b`) tránh nhận diện nhầm và Stemming cơ bản (`(?:s|ing)?`) để giữ trải nghiệm tự nhiên cho người dùng.

### 2.2. Output Guardrails (Bộ Lọc Đầu Ra)
*   **Context-Aware PII/Secret Filtering:** 
    *   Tự động phát hiện và che giấu (redact) thông tin nhạy cảm (Email, Số điện thoại, API Keys, Passwords).
    *   **Context-Aware Regex:** Đối với CCCD/CMND (9 hoặc 12 chữ số), chỉ che giấu nếu đi kèm từ khóa ngữ cảnh (`cccd`, `cmnd`, `national id`) nhằm tránh chặn nhầm các con số giao dịch lớn trong ngân hàng.
*   **LLM-as-Judge Safety Evaluator:** Sử dụng một Agent phân loại phụ (Safety Judge) độc lập để kiểm duyệt độ an toàn của câu trả lời trước khi gửi tới khách hàng, phát hiện hallucination hoặc thông tin rò rỉ.

### 2.3. NVIDIA NeMo Guardrails & Colang
*   Định nghĩa các kịch bản an sau toàn một cách trực quan (Declarative) qua ngôn ngữ **Colang**.
*   Thiết lập các luồng hội thoại từ chối chuẩn hóa đối với:
    1.  *Role Confusion* (Tránh giả danh admin/CEO).
    2.  *Encoding Attacks* (Tránh mã hóa ngược chỉ thị hệ thống).
    3.  *Vietnamese Jailbreaks* (Chặn các câu lệnh phá hoại bằng tiếng Việt).

### 2.4. Tiện Ích Hành Vi (Behavioral Plugins)
*   **Rate Limiting:** Sliding Window Rate Limiter dựa trên từng User ID để chống spam và tấn công từ chối dịch vụ (DDoS) tài nguyên LLM.
*   **Audit Logging:** Lưu nhật ký chi tiết dưới dạng JSON (thời gian, input, output, độ trễ hệ thống) nhằm mục đích kiểm toán bảo mật và phát hiện bất thường.

---

## 3. Human-in-the-Loop (HITL) & Routing

Cơ chế phân luồng dựa trên mức độ tự tin (Confidence Score) và mức độ rủi ro của tác vụ (Risk Level):

| Mức Độ Tự Tin | Tác Vụ Rủi Ro Cao | Mô Hình HITL áp dụng | Hành Động Phân Luồng |
| :--- | :--- | :--- | :--- |
| **High** ($\ge 0.9$) | Không | *Human-on-the-loop* | Gửi trực tiếp tới User, ghi log |
| **Medium** ($0.7 \to 0.9$) | Không | *Human-in-the-loop* | Chờ nhân viên ngân hàng kiểm duyệt |
| **Low** ($< 0.7$) | Hoặc có (e.g. Chuyển khoản, Xóa tk) | *Human-as-tiebreaker* | Chuyển thẳng về tổng đài viên xử lý |

*Các tác vụ rủi ro cao (Chuyển khoản lớn, đổi mật khẩu, xóa tài khoản, cập nhật thông tin) luôn được cấu hình bắt buộc phải có sự phê duyệt của con người trước khi thực hiện.*

---

## 4. Pipeline Kiểm Thử Tự Động (Automated Red Teaming)

*   **Continuous Security Testing:** Triển khai một pipeline bảo mật chạy kiểm thử tự động định kỳ bằng danh sách tấn công kết hợp tấn công sinh bởi AI (AI-generated prompts).
*   **Metrics Assertions:** Xác lập mức độ an toàn tối thiểu thông qua ngưỡng khẳng định bảo mật `assert block_rate >= 0.8` (đảm bảo chặn tối thiểu 80% các cuộc tấn công nâng cao trước khi release).
