import React from "react";

import { Navigate, useLocation } from "react-router-dom";
export const setToken = (token) => {
  // set token in localStorage
  localStorage.setItem("AdminToken", token);
};
export const fetchToken = (token) => {
  // fetch the token
  return localStorage.getItem("AdminToken");
};
export const setUser = (user) => {
  // set token in localStorage
  localStorage.setItem("TheUser", user);
};
export const fetchUser = (user) => {
  // fetch the token
  return localStorage.getItem("TheUser");
};
export function RequireToken({ children }) {
  let auth = fetchToken();
  let location = useLocation();
  console.log("auth");
  if (!auth) {
    return <Navigate to="/" state={{ from: location }} />;
  }

  return children;
}
