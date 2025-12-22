//Modules
import Button from "react-bootstrap/Button";
import Form from "react-bootstrap/Form";
import InputGroup from "react-bootstrap/InputGroup";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
//Styles
import "../Styles/Signup.css";

const apiBaseUrl =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:3000";

function Signup() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showpassword, setShowpassword] = useState(false);
  const navigate = useNavigate();
  const handleOnSubmit = async (e) => {
    e.preventDefault();
    let result = await fetch(`${apiBaseUrl}/api/signup`, {
      method: "post",
      body: JSON.stringify({ name, email, password }),
      headers: {
        "Content-Type": "application/json",
      },
    });
    result = await result.json();
    console.warn(result);
    if (result) {
      if (result.status) {
        alert("Data saved succesfully");
        navigate("/");
      } else {
        alert("Email has been registered, use other emial!");
      }
    }
    setEmail("");
    setName("");
    setPassword("");
  };

  return (
    <div className="SignupContainer">
      <h1>註冊</h1>
      <InputGroup className="mb-3 LoginInput">
        <InputGroup.Text id="inputGroup-sizing-default">名稱</InputGroup.Text>
        <Form.Control
          aria-label="Default"
          aria-describedby="inputGroup-sizing-default"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
      </InputGroup>
      <InputGroup className="mb-3 LoginInput">
        <InputGroup.Text id="inputGroup-sizing-default">信箱</InputGroup.Text>
        <Form.Control
          aria-label="Default"
          aria-describedby="inputGroup-sizing-default"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
      </InputGroup>
      <InputGroup className="mb-3 LoginInput">
        <InputGroup.Text id="inputGroup-sizing-default">密碼</InputGroup.Text>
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
    </div>
  );
}
export default Signup;
