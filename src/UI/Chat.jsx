import React, { useState, useEffect, useRef } from "react";
import { Container, Card, Form, Button, InputGroup, Spinner } from "react-bootstrap";
import { useNavigate } from "react-router-dom"; 
import { chatWithGemini } from "../utils/agentApi";
import TheNavbar from "./NavBar";
import "../Styles/Chat.css";

const Chat = () => {
  const navigate = useNavigate();
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef(null);

  // 自動捲動到底部
  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage = { role: "user", text: input };
    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      const response = await chatWithGemini(userMessage.text);
      setMessages(prev => [...prev, { role: "bot", text: response.data.reply }]);
    } catch (error) {
      setMessages(prev => [...prev, { role: "bot", text: "連線錯誤，請檢查後端服務是否啟動。" }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="chat-container">
      <TheNavbar />
      <Container className="py-5" style={{ maxWidth: "1000px" }}>
        
        {/* 標題與按鈕對齊外邊界 */}
        <div className="chat-header-wrapper">
          <h3 className="chat-title">股價預測分析 Agent</h3>
          <Button 
            className="back-home-btn" 
            onClick={() => navigate("/Home")}
          >
            返回首頁
          </Button>
        </div>

        <Card className="chat-card shadow">
          <Card.Body className="chat-body">
            {messages.length === 0 && (
              <div className="text-center text-muted py-5">
                請輸入 ETF 或個股代號，我將為您生成機器學習預測報告。
              </div>
            )}
            
            {messages.map((msg, index) => (
              <div 
                key={index} 
                className={`d-flex mb-4 ${msg.role === "user" ? "justify-content-end" : "justify-content-start"}`}
              >
                {/* Agent 頭像在左 */}
                {msg.role === "bot" && <div className="chat-icon me-3">🤖</div>}
                
                <div className={`message-bubble ${msg.role === "user" ? "user-bubble" : "bot-bubble"}`}>
                  {msg.text}
                </div>

                {/* 使用者頭像在右 */}
                {msg.role === "user" && <div className="chat-icon ms-3">👤</div>}
              </div>
            ))}
            
            {isLoading && (
              <div className="d-flex justify-content-start mb-4 align-items-center">
                <div className="chat-icon me-3">🤖</div>
                <div className="message-bubble bot-bubble text-muted">
                  <Spinner animation="grow" size="sm" className="me-2" variant="primary" />
                  AI 正在抓取實時數據並進行機器學習預測分析...
                </div>
              </div>
            )}
            <div ref={scrollRef} />
          </Card.Body>

          <Card.Footer className="chat-footer">
            <Form onSubmit={handleSend}>
              <InputGroup size="lg">
                <Form.Control
                  className="chat-input"
                  placeholder="詢問個股及 ETF 的股價預測分析（例如：分析 0050）"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  disabled={isLoading}
                />
                <Button className="send-button" variant="primary" type="submit" disabled={isLoading}>
                  傳送
                </Button>
              </InputGroup>
            </Form>
          </Card.Footer>
        </Card>
      </Container>
    </div>
  );
};

export default Chat;