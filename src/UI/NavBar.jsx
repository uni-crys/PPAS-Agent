import Container from "react-bootstrap/Container";
import Nav from "react-bootstrap/Nav";
import Navbar from "react-bootstrap/Navbar";
import { Link, useLocation } from "react-router-dom";

function TheNavbar() {
  const location = useLocation();
  const links = [
    ["/Home", "總覽"],
    ["/Chat", "AI 分析"],
    ["/ModelPipeline", "模型訓練"],
    ["/ModelPipelineTraining", "訓練結果"],
    ["/DeploymentPipeline", "模型管理"],
    ["/PredictionPipeline", "股價預測"],
  ];

  return (
    <Navbar expand="lg" className="app-navbar" sticky="top">
      <Container fluid="xl">
        <Navbar.Brand as={Link} to="/Home" className="app-brand">
          <span className="brand-mark">P</span>
          <span><strong>PPAS</strong><small>Prediction Studio</small></span>
        </Navbar.Brand>
        <Navbar.Toggle aria-controls="basic-navbar-nav" />
        <Navbar.Collapse id="basic-navbar-nav">
          <Nav className="mx-auto app-nav-links">
            {links.map(([path, label]) => (
              <Nav.Link
                key={path}
                as={Link}
                to={path}
                className={location.pathname === path ? "active" : ""}
              >
                {label}
              </Nav.Link>
            ))}
          </Nav>
          <Link to="/Profile" className="profile-link" aria-label="個人資料">
            <span className="profile-avatar">U</span>
            <span>帳戶</span>
          </Link>
        </Navbar.Collapse>
      </Container>
    </Navbar>
  );
}

export default TheNavbar;
