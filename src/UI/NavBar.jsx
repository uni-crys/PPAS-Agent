import Container from "react-bootstrap/Container";
import Nav from "react-bootstrap/Nav";
import Navbar from "react-bootstrap/Navbar";
import { Link } from "react-router-dom"; 

function TheNavbar(props) {
  return (
    <Navbar expand="lg" className="bg-body-tertiary">
      <Container>
        <Navbar.Brand as={Link} to="/Home">股價預測分析系統</Navbar.Brand>
        <Navbar.Toggle aria-controls="basic-navbar-nav" />
        <Navbar.Collapse id="basic-navbar-nav">
          <Nav className="me-auto">
            <Nav.Link as={Link} to="/Home">首頁</Nav.Link>
            <Nav.Link as={Link} to="/Chat">PPAS AI Agent</Nav.Link>
            <Nav.Link as={Link} to="/ModelPipeline">模型訓練</Nav.Link>
            <Nav.Link as={Link} to="/DeploymentPipeline">模型部署與刪除</Nav.Link>
            <Nav.Link as={Link} to="/PredictionPipeline">模型推論</Nav.Link>
          </Nav>
        </Navbar.Collapse>
        <Link to="/Profile">
          <img className="user" src="./IMG/user.png" alt="user" />
        </Link>
      </Container>
    </Navbar>
  );
}

export default TheNavbar;
