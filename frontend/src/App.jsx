import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Layout from "./components/layout/Layout.jsx";
import ProtectedRoute from "./components/layout/ProtectedRoute.jsx";
import Register from "./pages/Register.jsx";
import Wallets from "./pages/Wallets.jsx";
import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Transactions from "./pages/Transactions.jsx";
import Categories from "./pages/Categories.jsx";
import Analytics from "./pages/Analytics.jsx";
import Profile from "./pages/Profile";
import { onSessionExpired } from "./services/api";

function App() {

    const [token, setToken] = useState(
        localStorage.getItem("access_token")
    );

    const login = useCallback((newToken) => {
        localStorage.setItem("access_token", newToken);
        setToken(newToken);
    }, []);

    const logout = useCallback(() => {
        localStorage.removeItem("access_token");
        setToken(null);
    }, []);

    useEffect(() => {
        onSessionExpired(logout);
    }, [logout]);

    return (
        <BrowserRouter>
            <Routes>
                <Route
                    path="/login"
                    element={
                        token
                            ? <Navigate to="/" replace />
                            : <Login onLogin={login} />
                    }
                />
                <Route
                    path="/register"
                    element={<Register />}
                />
                <Route
                    element={
                        <ProtectedRoute token={token}>
                            <Layout onLogout={logout} />
                        </ProtectedRoute>
                    }
                >
                    <Route
                        path="/"
                        element={<Dashboard />}
                    />
                    <Route
                        path="/wallets"
                        element={<Wallets />}
                    />
                    <Route
                        path="/transactions"
                        element={<Transactions />}
                    />
                    <Route
                        path="/analytics"
                        element={<Analytics />}
                    />
                    <Route
                        path="/categories"
                        element={<Categories />}
                    />
                    <Route
                        path="/profile"
                        element={<Profile />}
                    />
                </Route>
            </Routes>
        </BrowserRouter>
    );
}

export default App;