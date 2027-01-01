import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";
import "../../styles/sidebar.css";

function Layout({ onLogout }) {

    return (
        <div className="page">
            <Sidebar onLogout={onLogout} />
            <main className="main-content">
                <Outlet />
            </main>
        </div>
    );
}

export default Layout;