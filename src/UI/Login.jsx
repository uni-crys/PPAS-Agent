//Modules
import Button from "react-bootstrap/Button";
import Form from "react-bootstrap/Form";
import InputGroup from "react-bootstrap/InputGroup";
import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { setToken, fetchToken, setUser } from "../Auth.jsx";
import axios from "axios";
//Styles
import "../Styles/Login.css";

const apiBaseUrl =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

console.log(apiBaseUrl);
function Login() {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [showpassword, setshowpassword] = useState(false);
  const navigate = useNavigate();
  axios.defaults.withCredentials = true;
  const handleOnSubmit = async (e) => {
    e.preventDefault();
    let result = await fetch(`${apiBaseUrl}/api/login`, {
      method: "POST",
      mode: "cors",
      body: JSON.stringify({ name, password }),
      headers: {
        "Content-Type": "application/json",
      },
      redirect: "follow",
    });
    result = await result.json();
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
        alert("Yor name or password is wrong!");
      }
    }
    setName("");
    setPassword("");
  };
  useEffect(() => {
    if (fetchToken()) {
      navigate("/Home");
    }
  }, [fetchToken()]);
  return (
    <div className="LoginContainer">
      <h1>登入</h1>
      {fetchToken() ? (
        <h3>你已經登入了</h3>
      ) : (
        <div className="LoginContainer-One">
          <InputGroup className="mb-3 LoginInput">
            <InputGroup.Text id="inputGroup-sizing-default">
              帳號
            </InputGroup.Text>
            <Form.Control
              aria-label="Default"
              aria-describedby="inputGroup-sizing-default"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </InputGroup>
          <InputGroup className="mb-3 LoginInput">
            <InputGroup.Text id="inputGroup-sizing-default">
              密碼
            </InputGroup.Text>
            <Form.Control
              type={showpassword ? "text" : "password"}
              aria-label="Default"
              aria-describedby="inputGroup-sizing-default"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </InputGroup>
          <Button variant="success" onClick={handleOnSubmit}>
            送出
          </Button>
          {/* <a href="/Signup">尚未註冊</a> */}
        </div>
      )}
    </div>
  );
}
export default Login;
