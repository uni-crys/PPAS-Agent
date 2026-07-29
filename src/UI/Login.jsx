//Modules
import Button from "react-bootstrap/Button";
import Form from "react-bootstrap/Form";
import InputGroup from "react-bootstrap/InputGroup";
import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { setToken, fetchToken, setUser } from "../Auth.jsx";
import { apiRequest } from "../utils/api";
//Styles
import "../Styles/Login.css";

function Login() {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const handleOnSubmit = async (e) => {
    e.preventDefault();
    const result = await apiRequest("/login", {
      method: "POST",
      body: JSON.stringify({ name, password }),
    });
    console.log("Login Result:", result);
    
    if (result) {
      if (result.status) {
        setToken(result.token);
        
        // --- 核心修改：確保存入 localStorage ---
        // 這樣 agentApi.js 才能透過 localStorage.getItem("user") 拿到帳號
        localStorage.setItem("user", result.user); 
        
        setUser(result.user); // 這是你原本就有的
        navigate("/Home");
      } else {
        setError("帳號或密碼錯誤，請重新確認。");
      }
    }
    setName("");
    setPassword("");
  };
  useEffect(() => {
    if (fetchToken()) {
      navigate("/Home");
    }
  }, [navigate]);
  return (
    <div className="LoginContainer">
      <aside className="login-showcase">
        <div className="login-brand"><span>P</span><strong>PPAS</strong></div>
        <div>
          <p>PRICE PREDICTION AS A SERVICE</p>
          <h1>從資料到部署，<br />打造你的股價預測模型。</h1>
          <div className="login-features">
            <span>✓ 四種真實訓練模型</span>
            <span>✓ Atlas 資料持久化</span>
            <span>✓ 完整部署與推論流程</span>
          </div>
        </div>
        <small>Prediction Studio · 2026</small>
      </aside>
      {fetchToken() ? (
        <h3>你已經登入了</h3>
      ) : (
        <form className="LoginContainer-One" onSubmit={handleOnSubmit}>
          <div className="login-form-head">
            <span className="mobile-login-mark">P</span>
            <p>歡迎回來</p>
            <h2>登入 PPAS 工作台</h2>
            <small>輸入帳號密碼以繼續管理你的模型。</small>
          </div>
          {error && <div className="alert alert-danger">{error}</div>}
          <label>帳號</label>
          <InputGroup className="LoginInput">
            <Form.Control
              aria-label="帳號"
              placeholder="請輸入帳號"
              value={name}
              onChange={(e) => { setName(e.target.value); setError(""); }}
            />
          </InputGroup>
          <label>密碼</label>
          <InputGroup className="LoginInput">
            <Form.Control
              type="password"
              aria-label="密碼"
              placeholder="請輸入密碼"
              value={password}
              onChange={(e) => { setPassword(e.target.value); setError(""); }}
            />
          </InputGroup>
          <Button type="submit" className="login-submit">
            登入工作台 <span>→</span>
          </Button>
          <p className="login-signup">還沒有帳號？ <button type="button" onClick={() => navigate("/Signup")}>建立新帳號</button></p>
        </form>
      )}
    </div>
  );
}
export default Login;
