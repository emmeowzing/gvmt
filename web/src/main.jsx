import React from "react";
import {createRoot} from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";

import {enterpriseDestination} from "./cutover.mjs";

const destination=enterpriseDestination(location);
if(destination) location.replace(destination);
else createRoot(document.getElementById("root")).render(<App/>);
