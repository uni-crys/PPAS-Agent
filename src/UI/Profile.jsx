import React from "react";
import { useNavigate } from "react-router-dom";
import TheNavbar from "./NavBar";
import Button from "react-bootstrap/Button";
import "../Styles/Profile.css";
export default function Profile() {
  const navigate = useNavigate();
  const signOut = () => {
    localStorage.removeItem("AdminToken");
    localStorage.removeItem("TheUser");
    navigate("/");
  };
  return (
    <div>
      <TheNavbar />
      <div className="profilecontainer">
        <h1>Profile Page</h1>
        <p>Hi, this is your profile</p>
        <div>
          <Button
            className="profile-button"
            variant="success"
            onClick={signOut}
          >
            Sign Out
          </Button>
          <Button className="profile-button" variant="success" href="./Signup">
            Sign Up
          </Button>
        </div>
      </div>
    </div>
  );
}
